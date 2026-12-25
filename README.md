# Zippto Night Owl — Analytics Report & CFO Memo

**Track:** India AI Open · Round 2 · Data Analyst (Gen AI) — Build  
**Dataset:** 16 weeks (Aug 3 – Nov 22, 2026)  
**Night launch:** September 28, 2026 (56 nights)  
**Author:** Adulla Kalyan Deep (`Kalyandeep090`)

---

## Executive Verdict

**Do NOT scale Night Owl (00:00–04:00 IST) as currently priced.**

1. End the unrestricted free-delivery promotion across all cities.
2. Pause night operations in Hyderabad and Gurugram, which contribute approximately 84% of total night losses.
3. Retain Bengaluru and Mumbai for a four-week paid-delivery profitability test, evaluating consolidated night stores and a higher minimum order value as hypotheses to validate.

## Headline Metrics

**Since launch: September 28 – November 22, 2026**

- **Delivered orders:** 316,981 across all 16 weeks; 173,726 since launch (29,343 night / 144,383 non-night).
- **Night contribution margin:** −₹21.52/order after allocating ₹20,60,800 in night-store fixed costs; total night loss of approximately ₹6.32 lakh.
- **Non-night contribution margin:** +₹97.17/order before night-store fixed costs.
- **Night CM by city:** Hyderabad (−₹52.14/order), Gurugram (−₹50.65/order), Mumbai (−₹9.41/order), Bengaluru (−₹1.77/order).

## A/B Experiment: Free Delivery vs. Control

**42,000 assigned customers**

- **Assignment integrity:** 0 unmatched delivered customers.
- **SRM:** Passed (χ² = 0.9147, p = 0.3389).
- **Pre-launch balance:** Passed (p = 0.8257).
- **Night-order frequency:** +14.85% (p = 1.661e-10).
- **Night conversion:** +0.35 percentage points (+1.67% relative), not statistically significant (p = 0.3773).
- **CM before store costs per assigned user:** −₹12.48 (−30.96%, p = 5.503e-48).
- **Weekly frequency lift:** Descriptively declined from +36.57% in Week 1 to −0.03% in Week 8.

Free delivery increased night-order frequency but did not significantly improve conversion. It also reduced contribution margin per assigned user.

## Bonus Analysis: Daytime Behaviour

Night users averaged 3.439 daytime orders/user compared with 3.437 for non-night users. Their average daytime GMV was ₹1,976.55 versus ₹1,978.02.

This is an observational comparison and does not establish causality.

## Deliverables

- **Live Streamlit Dashboard:** https://zippto-night-owl-analytics-zkt64qpyqntslwsjdpmzfg.streamlit.app/
- **Final Report & CFO Memo:** Available in [`report/`](./report/).

## Key Scripts

- `00_inspect.py` — Initial schema and raw data inspection.
- `01_audit.py` — Data quality audit: duplicates, UTC/IST timestamps and city spellings.
- `02_clean_and_answer.py` — Cleaning pipeline, unit economics and 12 business questions.
- `03_experiment_analysis.py` — SRM, balance, Welch's t-tests, confidence intervals, weekly lift and daytime observational comparison.
- `app.py` — Interactive Streamlit + Plotly dashboard.

## Run Locally

```bash
pip install -r requirements.txt
streamlit run app.py
```
