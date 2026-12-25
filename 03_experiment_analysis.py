import numpy as np
import pandas as pd
from scipy import stats

delivered = pd.read_csv("data/clean/orders_delivered.csv", parse_dates=["created_at_ist"])
exp = pd.read_csv("data/raw/experiment_assignment.csv")

# ---------------------------------------------------------
# 0. Experiment Assignment Integrity Checks
# ---------------------------------------------------------
assert exp["customer_id"].is_unique, "Duplicate customer IDs in experiment assignment."
assert exp["experiment_group"].isin(["free_delivery", "control"]).all(), "Unexpected experiment group label."

delivered_customers = set(delivered["customer_id"].dropna())
assigned_customers = set(exp["customer_id"].dropna())
unmatched = delivered_customers - assigned_customers
print("=== 0. ASSIGNMENT INTEGRITY CHECK ===")
print(f"Unique assigned customers: {len(assigned_customers):,}")
print(f"Delivered customers without assignment: {len(unmatched):,}")

sl = delivered[delivered["since_launch"]].copy()
pre = delivered[~delivered["since_launch"]].copy()
sl_night = sl[sl["is_night"]].copy()
sl_day = sl[~sl["is_night"]].copy()

# ---------------------------------------------------------
# 1. Sample Ratio Mismatch (SRM) Check
# ---------------------------------------------------------
grp_counts = exp["experiment_group"].value_counts()
n_free = grp_counts["free_delivery"]
n_ctrl = grp_counts["control"]
chi2_srm, p_srm = stats.chisquare([n_free, n_ctrl])
print("\n=== 1. SRM CHECK (50/50 Randomization) ===")
print(f"free_delivery: {n_free:,} | control: {n_ctrl:,} | total: {n_free+n_ctrl:,}")
print(f"Chi2 = {chi2_srm:.4f}, p-value = {p_srm:.4f} -> {'PASS (No SRM)' if p_srm >= 0.01 else 'WARNING (SRM detected)'}")

# ---------------------------------------------------------
# 2. Pre-Launch Balance Check (Orders before 28 Sep 2026)
# ---------------------------------------------------------
pre_user = exp[["customer_id", "experiment_group"]].merge(
    pre.groupby("customer_id", as_index=False).agg(pre_orders=("order_id", "count"), pre_gmv=("gmv", "sum")),
    on="customer_id", how="left"
).fillna({"pre_orders": 0, "pre_gmv": 0.0})

p_free = pre_user[pre_user["experiment_group"] == "free_delivery"]["pre_orders"]
p_ctrl = pre_user[pre_user["experiment_group"] == "control"]["pre_orders"]
_, pval_pre = stats.ttest_ind(p_free, p_ctrl, equal_var=False)
print("\n=== 2. PRE-LAUNCH BALANCE CHECK ===")
print(f"Pre-launch orders/user -> free_delivery: {p_free.mean():.4f} | control: {p_ctrl.mean():.4f} | p={pval_pre:.4f}")

# ---------------------------------------------------------
# 3. Core Experiment Metrics (Customer-Level Welch t-test & CIs)
# ---------------------------------------------------------
user_night = exp[["customer_id", "experiment_group"]].merge(
    sl_night.groupby("customer_id", as_index=False).agg(
        night_orders=("order_id", "count"),
        night_gmv=("gmv", "sum"),
        night_cm_before_store=("cm_before_store", "sum")
    ),
    on="customer_id", how="left"
).fillna({"night_orders": 0, "night_gmv": 0.0, "night_cm_before_store": 0.0})
user_night["converted"] = (user_night["night_orders"] >= 1).astype(int)

# Conditional on ordering at night (descriptive only; not a clean causal ITT comparison)
cust_night_only = sl_night.groupby(["customer_id", "experiment_group"], as_index=False).agg(
    cust_aov=("gmv", "mean"),
    cust_cm_per_order=("cm_before_store", "mean"),
)

def compare_means(df_sub, col, label):
    a = df_sub[df_sub["experiment_group"] == "free_delivery"][col]
    b = df_sub[df_sub["experiment_group"] == "control"][col]
    va, vb = a.var(ddof=1), b.var(ddof=1)
    na, nb = len(a), len(b)
    diff = a.mean() - b.mean()
    se = np.sqrt(va / na + vb / nb)
    df_welch = (va / na + vb / nb) ** 2 / ((va / na) ** 2 / (na - 1) + (vb / nb) ** 2 / (nb - 1))
    t_crit = stats.t.ppf(0.975, df_welch)
    ci_lo, ci_hi = diff - t_crit * se, diff + t_crit * se
    _, pval = stats.ttest_ind(a, b, equal_var=False)
    lift = 100.0 * diff / b.mean() if b.mean() != 0 else np.nan
    print(f"{label:<42} | Treat={a.mean():>8.4f} | Ctrl={b.mean():>8.4f} | Diff={diff:>+8.4f} ({lift:>+6.2f}%) | 95% CI [{ci_lo:>+.4f}, {ci_hi:>+.4f}] | p={pval:.4g}")

print("\n=== 3. EXPERIMENT READOUT (Customer-Level Welch 95% CI & p-values) ===")
compare_means(user_night, "converted", "Conversion (% >=1 night order)")
compare_means(user_night, "night_orders", "Frequency (night orders/user)")
compare_means(user_night, "night_cm_before_store", "CM before store/assigned user")
print("--- Descriptive only (conditional on placing a night order) ---")
compare_means(cust_night_only, "cust_aov", "Descriptive AOV among night buyers")
compare_means(cust_night_only, "cust_cm_per_order", "Descriptive CM/order among night buyers")

# ---------------------------------------------------------
# 4. Novelty Effect Check (Week-by-Week Lift since launch)
# ---------------------------------------------------------
sl_night["week_num"] = ((sl_night["created_at_ist"] - pd.Timestamp("2026-09-28")).dt.days // 7) + 1
wk = sl_night.groupby(["week_num", "experiment_group"])["order_id"].count().unstack(fill_value=0)
wk["freq_free"] = wk["free_delivery"] / n_free
wk["freq_ctrl"] = wk["control"] / n_ctrl
wk["lift_pct"] = 100.0 * (wk["freq_free"] - wk["freq_ctrl"]) / wk["freq_ctrl"]
print("\n=== 4. NOVELTY EFFECT CHECK (Week-by-Week since launch) ===")
print(wk[["free_delivery", "control", "freq_free", "freq_ctrl", "lift_pct"]].round(4).to_string())

# ---------------------------------------------------------
# 5. BONUS (OBSERVATIONAL): Daytime Orders — Night vs Non-Night Users
# Note: Observational comparison only; does not prove causality.
# ---------------------------------------------------------
night_users = set(sl_night["customer_id"].unique())
day_per_user = exp[["customer_id", "experiment_group"]].merge(
    sl_day.groupby("customer_id", as_index=False).agg(day_orders=("order_id", "count"), day_gmv=("gmv", "sum")),
    on="customer_id", how="left"
).fillna({"day_orders": 0, "day_gmv": 0.0})
day_per_user["is_night_user"] = day_per_user["customer_id"].isin(night_users)

print("\n=== 5. BONUS (OBSERVATIONAL): DAYTIME ORDERS — NIGHT VS NON-NIGHT USERS ===")
print(day_per_user.groupby("is_night_user").agg(
    users=("customer_id", "count"),
    avg_day_orders=("day_orders", "mean"),
    avg_day_gmv=("day_gmv", "mean")
).round(3).to_string())
