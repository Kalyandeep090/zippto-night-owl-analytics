import json
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl Analytics", layout="wide", page_icon="🦉")

@st.cache_data
def load_data():
    df = pd.read_csv("data/clean/orders_delivered.csv", parse_dates=["created_at_ist"])
    stores = pd.read_csv("data/raw/stores.csv")
    exp = pd.read_csv("data/raw/experiment_assignment.csv")
    with open("data/raw/cost_sheet.json", "r", encoding="utf-8") as f:
        costs = json.load(f)
    # Add week number since launch (1..8) and calendar week
    launch_dt = pd.Timestamp("2026-09-28")
    df["week_label"] = df["created_at_ist"].dt.to_period("W").astype(str)
    df["launch_week"] = np.where(
        df["since_launch"],
        "L-Wk " + (((df["created_at_ist"] - launch_dt).dt.days // 7) + 1).astype(str),
        "Pre-Launch"
    )
    df["hour_band"] = df["period"]  # Night (00-04 IST) vs Day
    return df, stores, exp, costs

df, stores, exp, costs = load_data()
NIGHT_STORE_COST = costs["night_store_cost_per_store_per_night_inr"]

st.title("🦉 Zippto Night Owl — Unit Economics & Experiment Dashboard")
st.caption("India AI Open · Round 2 · Data Analyst (Gen AI) | Cleaned IST Data (16 weeks: Aug 3 – Nov 22, 2026)")

# ---------------- SIDEBAR FILTERS ----------------
st.sidebar.header("Filters")
scope = st.sidebar.radio("Time Scope", ["Since Launch (Sep 28+)", "All 16 Weeks"], index=0)
cities = st.sidebar.multiselect("City", sorted(df["city_clean"].unique()), default=sorted(df["city_clean"].unique()))
hour_bands = st.sidebar.multiselect("Hour Band", ["Night", "Day"], default=["Night", "Day"])
weeks = st.sidebar.multiselect("Week", sorted(df["launch_week"].unique()), default=sorted(df["launch_week"].unique()))
exp_groups = st.sidebar.multiselect("Experiment Group", ["free_delivery", "control"], default=["free_delivery", "control"])

fdf = df.copy()
if scope == "Since Launch (Sep 28+)":
    fdf = fdf[fdf["since_launch"]]
fdf = fdf[
    (fdf["city_clean"].isin(cities)) &
    (fdf["hour_band"].isin(hour_bands)) &
    (fdf["launch_week"].isin(weeks)) &
    (fdf["experiment_group"].isin(exp_groups))
]

if fdf.empty:
    st.warning("No orders match the current filter selection. Please widen your filters.")
    st.stop()

# Night store cost calculation for selected scope (pro-rated by selected cities & dates)
night_stores_selected = stores[(stores["night_enabled"]) & (stores["city"].isin(cities))]
sl_dates_in_filter = fdf[fdf["since_launch"] & fdf["is_night"]]["order_date_ist"].nunique()
total_night_store_cost = len(night_stores_selected) * sl_dates_in_filter * NIGHT_STORE_COST if "Night" in hour_bands else 0.0
total_cm = fdf["cm_before_store"].sum() - total_night_store_cost
cm_per_order = total_cm / len(fdf)

# Repeat rate & On-time %
cust_counts = fdf.groupby("customer_id")["order_id"].count()
repeat_rate = 100.0 * (cust_counts >= 2).mean()
on_time_pct = 100.0 * fdf["on_time"].mean()
refund_rate = 100.0 * fdf["refund_gmv"].sum() / fdf["gmv"].sum() if fdf["gmv"].sum() > 0 else 0.0

# ---------------- KPI CARDS ----------------
k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.metric("Delivered Orders", f"{len(fdf):,}")
k2.metric("Net GMV", f"₹{fdf['net_gmv'].sum()/1e6:.2f}M")
k3.metric("AOV (GMV)", f"₹{fdf['gmv'].mean():,.1f}")
k4.metric("CM / Order", f"₹{cm_per_order:,.2f}")
k5.metric("Repeat Rate", f"{repeat_rate:.1f}%")
k6.metric("On-Time %", f"{on_time_pct:.1f}%")

st.markdown("---")

# ---------------- CHARTS ----------------
c1, c2 = st.columns(2)

with c1:
    st.subheader("CM / Order by City & Hour Band (Before Store Cost)")
    city_hb = fdf.groupby(["city_clean", "hour_band"], as_index=False).agg(
        orders=("order_id", "count"),
        cm_before_store=("cm_before_store", "sum")
    )
    city_hb["cm_per_order"] = city_hb["cm_before_store"] / city_hb["orders"]
    fig1 = px.bar(city_hb, x="city_clean", y="cm_per_order", color="hour_band", barmode="group",
                  labels={"city_clean": "City", "cm_per_order": "CM before store (₹/order)", "hour_band": "Period"},
                  text_auto=".1f", color_discrete_map={"Night": "#1f4e79", "Day": "#2e8b57"})
    fig1.add_hline(y=0, line_dash="dash", line_color="red")
    st.plotly_chart(fig1, use_container_width=True)

with c2:
    st.subheader("Experiment Novelty Effect: Night Orders / User by Week")
    sl_n = df[(df["since_launch"]) & (df["is_night"]) & (df["city_clean"].isin(cities))].copy()
    if not sl_n.empty:
        n_free = exp[exp["experiment_group"] == "free_delivery"]["customer_id"].nunique()
        n_ctrl = exp[exp["experiment_group"] == "control"]["customer_id"].nunique()
        wk = sl_n.groupby(["launch_week", "experiment_group"])["order_id"].count().unstack(fill_value=0)
        for col in ["free_delivery", "control"]:
            if col not in wk.columns:
                wk[col] = 0
        wk["lift_pct"] = 100.0 * ((wk["free_delivery"] / n_free) - (wk["control"] / n_ctrl)) / (wk["control"] / n_ctrl).replace(0, np.nan)
        wk = wk.reset_index().sort_values("launch_week")
        fig2 = px.line(wk, x="launch_week", y="lift_pct", markers=True,
                       labels={"launch_week": "Launch Week", "lift_pct": "Lift % (Free Delivery vs Control)"})
        fig2.add_hline(y=0, line_dash="dash", line_color="red")
        st.plotly_chart(fig2, use_container_width=True)

# ---------------- DRILL-DOWN ----------------
st.subheader("Drill-Down: City × Hour Breakdown")
drill_city = st.selectbox("Select a city to drill down by hour (IST):", sorted(fdf["city_clean"].unique()))
hdf = fdf[fdf["city_clean"] == drill_city].groupby("hour_ist", as_index=False).agg(
    orders=("order_id", "count"),
    aov=("gmv", "mean"),
    on_time_pct=("on_time", lambda s: 100.0 * s.mean()),
    cm_before_store=("cm_before_store", lambda s: s.mean())
)
fig3 = go.Figure()
fig3.add_trace(go.Bar(x=hdf["hour_ist"], y=hdf["orders"], name="Orders", marker_color="#4a90e2"))
fig3.add_trace(go.Scatter(x=hdf["hour_ist"], y=hdf["on_time_pct"], name="On-Time %", yaxis="y2", mode="lines+markers", line=dict(color="#e67e22")))
fig3.update_layout(
    xaxis_title="Hour of Day (IST)",
    yaxis=dict(title="Delivered Orders"),
    yaxis2=dict(title="On-Time %", overlaying="y", side="right", range=[0, 100]),
    legend=dict(orientation="h", y=1.12)
)
st.plotly_chart(fig3, use_container_width=True)

with st.expander("View Filtered Summary Table"):
    summary_tbl = fdf.groupby(["city_clean", "hour_band"], as_index=False).agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        net_gmv=("net_gmv", "sum"),
        aov=("gmv", "mean"),
        on_time_pct=("on_time", lambda s: 100.0 * s.mean()),
        refund_gmv=("refund_gmv", "sum"),
        cm_before_store=("cm_before_store", "sum")
    )
    summary_tbl["refund_rate_pct"] = 100.0 * summary_tbl["refund_gmv"] / summary_tbl["gmv"]
    st.dataframe(summary_tbl.round(2), use_container_width=True)
