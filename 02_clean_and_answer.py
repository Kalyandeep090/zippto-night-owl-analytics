import os
import json
import numpy as np
import pandas as pd

os.makedirs("data/clean", exist_ok=True)

# 1. Load raw data
raw = pd.read_csv("data/raw/orders.csv", low_memory=False)
stores = pd.read_csv("data/raw/stores.csv")
riders_cost = pd.read_csv("data/raw/cost_rider_by_hour.csv")
exp = pd.read_csv("data/raw/experiment_assignment.csv")
with open("data/raw/cost_sheet.json", "r", encoding="utf-8") as f:
    costs = json.load(f)

GM_RATE = costs["gross_margin_on_goods"]          # 0.22
PKG_COST = costs["packaging_cost_per_order"]      # 7.0
NIGHT_STORE_COST = costs["night_store_cost_per_store_per_night_inr"]  # 2300.0

audit_log = []
df = raw.copy()
audit_log.append(("Raw rows in orders.csv", len(df), 0))

# Q11: Raw rows stamped in UTC (legacy_pos / ending with 'Z')
raw_utc_count = int(df["created_at"].astype(str).str.endswith("Z").sum())
print(f"[Q11] Raw rows stamped in UTC: {raw_utc_count:,}")

# 2. Remove exact duplicate rows
before = len(df)
df = df.drop_duplicates().copy()
exact_dups_removed = before - len(df)
audit_log.append(("After dropping exact duplicates", len(df), exact_dups_removed))

# 3. Remove test orders
before = len(df)
df = df[~df["is_test"].fillna(False)].copy()
test_removed = before - len(df)
audit_log.append(("After removing test orders (is_test=True)", len(df), test_removed))

# 4. Standardize city spellings
city_map = {
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
    "mumbai": "Mumbai", "bombay": "Mumbai",
    "gurugram": "Gurugram", "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}
df["city_clean"] = df["city"].astype(str).str.strip().str.lower().map(city_map)
assert df["city_clean"].isna().sum() == 0, "Unmapped city found!"

# 5. Parse timestamps -> Convert UTC rows to IST (Asia/Kolkata, +05:30)
is_utc = df["created_at"].astype(str).str.endswith("Z")
ts_ist = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns]")

ts_utc = pd.to_datetime(df.loc[is_utc, "created_at"], utc=True).dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
ts_local = pd.to_datetime(df.loc[~is_utc, "created_at"])

ts_ist.loc[is_utc] = ts_utc
ts_ist.loc[~is_utc] = ts_local
df["created_at_ist"] = ts_ist
df["order_date_ist"] = df["created_at_ist"].dt.date
df["hour_ist"] = df["created_at_ist"].dt.hour
df["is_night"] = df["hour_ist"].isin([0, 1, 2, 3])
df["period"] = np.where(df["is_night"], "Night", "Day")

LAUNCH_DT = pd.Timestamp("2026-09-28 00:00:00")
df["since_launch"] = df["created_at_ist"] >= LAUNCH_DT

# 6. Check duplicate order_ids within DELIVERED & REFUNDED
delivered = df[df["status"] == "DELIVERED"].copy()
dup_delivered_ids = delivered.duplicated(subset=["order_id"]).sum()
if dup_delivered_ids > 0:
    before = len(delivered)
    delivered = delivered.drop_duplicates(subset=["order_id"], keep="first").copy()
    print(f"Extra duplicate DELIVERED order_ids removed: {before - len(delivered)}")

refunds = df[df["status"] == "REFUNDED"].copy()
refunds["base_order_id"] = refunds["order_id"].astype(str).str.replace(r"-R$", "", regex=True)
dup_refund_ids = refunds.duplicated(subset=["order_id"]).sum()
if dup_refund_ids > 0:
    before = len(refunds)
    refunds = refunds.drop_duplicates(subset=["order_id"], keep="first").copy()
    print(f"Extra duplicate REFUNDED order_ids removed: {before - len(refunds)}")

cancelled = df[df["status"] == "CANCELLED"].copy()

print("\n=== M1: DATA QUALITY SUMMARY ===")
for step, remaining, removed in audit_log:
    print(f"{step:<45} | rows={remaining:>7,} | removed={removed:>6,}")
print(f"Cancelled rows excluded (status=CANCELLED)    | rows={len(cancelled):>7,}")
print(f"Refund rows linked via order_id (separate)    | rows={len(refunds):>7,}")
print(f"Clean DELIVERED orders (all 16 weeks)         | rows={len(delivered):>7,}")

# 7. Attach refund amount to each delivered order
ref_agg = refunds.groupby("base_order_id", as_index=False)["gmv"].sum().rename(
    columns={"base_order_id": "order_id", "gmv": "refund_gmv_neg"}
)
delivered = delivered.merge(ref_agg, on="order_id", how="left")
delivered["refund_gmv"] = delivered["refund_gmv_neg"].fillna(0.0).abs()
delivered["net_gmv"] = delivered["gmv"] - delivered["refund_gmv"]

# 8. Attach rider cost, packaging cost, net revenue, on-time flag
delivered = delivered.merge(riders_cost, left_on="hour_ist", right_on="hour", how="left").drop(columns=["hour"])
delivered["packaging_cost"] = PKG_COST
delivered["net_revenue"] = GM_RATE * (delivered["gmv"] - delivered["discount"]) + delivered["delivery_fee"]
delivered["cm_before_store"] = delivered["net_revenue"] - delivered["rider_cost_per_order"] - delivered["packaging_cost"]
delivered["on_time"] = delivered["delivered_minutes"] <= delivered["promised_minutes"]

# 9. Build full store-nights calendar since launch (including 0-order nights!)
sl_dates = pd.date_range(start=LAUNCH_DT.normalize(), end=delivered["created_at_ist"].max().normalize(), freq="D")
night_stores = stores[stores["night_enabled"] == True][["store_id", "city"]].copy()
n_days_since_launch = len(sl_dates)
n_night_stores = len(night_stores)
total_night_store_cost = n_days_since_launch * n_night_stores * NIGHT_STORE_COST
print(f"\nSince-launch dates: {sl_dates[0].date()} to {sl_dates[-1].date()} ({n_days_since_launch} nights)")
print(f"Night-enabled stores: {n_night_stores} | Total night store cost: ₹{total_night_store_cost:,.0f}")

# Also build per-city night store cost
city_night_store_cost = night_stores.groupby("city").size().rename("n_stores").reset_index()
city_night_store_cost["night_store_cost"] = city_night_store_cost["n_stores"] * n_days_since_launch * NIGHT_STORE_COST

# 10. Merge experiment group
delivered = delivered.merge(exp[["customer_id", "experiment_group"]], on="customer_id", how="left")

# Save clean datasets for Streamlit dashboard & SQL notebook
delivered.to_csv("data/clean/orders_delivered.csv", index=False)
refunds.to_csv("data/clean/refunds_clean.csv", index=False)

# ==========================================================
# ANSWER ALL 12 BUSINESS QUESTIONS
# ==========================================================
sl = delivered[delivered["since_launch"]].copy()
sl_night = sl[sl["is_night"]].copy()
sl_day = sl[~sl["is_night"]].copy()

print("\n" + "=" * 60)
print("THE 12 BUSINESS QUESTIONS — ANSWERS")
print("=" * 60)

# Q1
print(f"Q1. Delivered orders after cleaning (all 16 wks): {len(delivered):,}")

# Q2
q2 = sl.groupby("city_clean")["net_gmv"].sum().sort_values(ascending=False)
print("\nQ2. Net GMV by city since launch (ranked):")
for i, (city, val) in enumerate(q2.items(), 1):
    print(f"    {i}. {city:<10} ₹{val:,.2f}")

# Q3
q3 = 100.0 * len(sl_night) / len(sl)
print(f"\nQ3. Share of orders since launch that are night: {q3:.2f}% ({len(sl_night):,} / {len(sl):,})")

# Q4
print(f"\nQ4. AOV (GMV) since launch:")
print(f"    Night: ₹{sl_night['gmv'].mean():,.2f}")
print(f"    Day:   ₹{sl_day['gmv'].mean():,.2f}")

# Q5
print(f"\nQ5. On-time % since launch:")
print(f"    Night: {100.0 * sl_night['on_time'].mean():.2f}%")
print(f"    Day:   {100.0 * sl_day['on_time'].mean():.2f}%")

# Q6
cm_night_total = sl_night["cm_before_store"].sum() - total_night_store_cost
cm_night_per_order = cm_night_total / len(sl_night)
cm_day_per_order = sl_day["cm_before_store"].mean()
print(f"\nQ6. Contribution Margin per order since launch:")
print(f"    Night (incl. all night store costs): ₹{cm_night_per_order:,.2f}  (total: ₹{cm_night_total:,.2f})")
print(f"    Day:                                 ₹{cm_day_per_order:,.2f}")

# Q7
q7 = sl_night.groupby("city_clean", as_index=False).agg(
    orders=("order_id", "count"),
    cm_before_store=("cm_before_store", "sum")
).merge(city_night_store_cost, left_on="city_clean", right_on="city", how="left")
q7["cm_total"] = q7["cm_before_store"] - q7["night_store_cost"]
q7["cm_per_order"] = q7["cm_total"] / q7["orders"]
q7 = q7.sort_values("cm_per_order")
print("\nQ7. Contribution Margin per night order by city:")
print(q7[["city_clean", "orders", "night_store_cost", "cm_total", "cm_per_order"]].to_string(index=False))
print(f"    -> Most negative city: {q7.iloc[0]['city_clean']} (₹{q7.iloc[0]['cm_per_order']:,.2f}/order)")

# Q8
cust_night_cnt = sl_night.groupby("customer_id")["order_id"].count()
repeat_rate = 100.0 * (cust_night_cnt >= 2).mean()
print(f"\nQ8. Night repeat rate (2+ night orders since launch): {repeat_rate:.2f}% ({(cust_night_cnt >= 2).sum():,} / {len(cust_night_cnt):,} users)")

# Q9
ref_rate_night = 100.0 * sl_night["refund_gmv"].sum() / sl_night["gmv"].sum()
ref_rate_day = 100.0 * sl_day["refund_gmv"].sum() / sl_day["gmv"].sum()
print(f"\nQ9. Refund rate (refunded GMV / GMV) since launch:")
print(f"    Night: {ref_rate_night:.2f}%")
print(f"    Day:   {ref_rate_day:.2f}%")

# Q10
print(f"\nQ10. Exact duplicate order rows removed: {exact_dups_removed:,}")

# Q11
print(f"Q11. Raw rows with timestamps in UTC: {raw_utc_count:,}")

# Q12
assigned_counts = exp["experiment_group"].value_counts()
night_by_grp = sl_night.groupby("experiment_group")["order_id"].count()
freq_free = night_by_grp["free_delivery"] / assigned_counts["free_delivery"]
freq_ctrl = night_by_grp["control"] / assigned_counts["control"]
lift_pct = 100.0 * (freq_free - freq_ctrl) / freq_ctrl
print(f"\nQ12. Experiment — night orders per assigned user since launch:")
print(f"    free_delivery: {freq_free:.4f} ({night_by_grp['free_delivery']:,} / {assigned_counts['free_delivery']:,})")
print(f"    control:       {freq_ctrl:.4f} ({night_by_grp['control']:,} / {assigned_counts['control']:,})")
print(f"    % lift:        +{lift_pct:.2f}%")
