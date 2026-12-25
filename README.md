# Zippto Night Owl — Analytics Report & CFO Memo

**Track:** India AI Open · Round 2 · Data Analyst (Gen AI) — Build  
**Dataset:** 16 weeks (Aug 3 – Nov 22, 2026) · Night launch: Sep 28, 2026 (56 nights)  
**Author:** Adulla Kalyan Deep (`Kalyandeep090`)

---

## Executive Verdict
**Do NOT scale Night Owl (00:00–04:00 IST) as currently priced.**  
1. Immediately **end the unrestricted free-delivery promotion** across all cities.  
2. **Pause night operations in Hyderabad and Gurugram**, which drive **84%** of total night losses.  
3. Keep **Bengaluru and Mumbai** running for a **4-week paid-delivery profitability test** (testing consolidated night stores and a higher MOV threshold as experiments to validate).

---

## Headline Metrics (Since Launch: Sep 28 – Nov 22, 2026)
* **Delivered Orders:** `316,981` (all 16 wks) · `173,726` since launch (`29,343` night / `144,383` non-night)
* **Night vs. Non-Night CM / Order:** **−₹21.52/order** (fully loaded with ₹20,60,800 fixed night-store costs; total loss **−₹6.32 lakh**) vs. **+₹97.17/order** (non-night, before night-store fixed costs)
* **Night Losses by City:** Hyderabad (`−₹52.14/order`) · Gurugram (`−₹50.65/order`) · Mumbai (`−₹9.41/order`) · Bengaluru (`−₹1.77/order`)
* **A/B Experiment (`free_delivery` vs. `control`, 42,000 users):**
  * **SRM & Balance:** Passed (χ² = 0.9147, p = 0.3389 · Pre-launch p = 0.8257 · 0 unmatched)
  * **Frequency Lift:** **+14.85%** (p = 1.661e-10)
  * **Conversion:** +0.35 pp (+1.67%), **not statistically significant** (p = 0.3773)
  * **CM before store / assigned user:** **−₹12.48 (−30.96%)** (p = 5.503e-48)
  * **Weekly Lift:** Descriptively faded from **+36.57%** (Week 1) to **−0.03%** (Week 8)

---

## Deliverables & Links
* **Live Streamlit Dashboard:** (https://zippto-night-owl-analytics-zkt64qpyqntslwsjdpmzfg.streamlit.app/)
* **Final Report & CFO Memo (PDF):** Available in [`report/`](./report/)
* **Key Scripts:**
  * `00_inspect.py` — Initial schema & raw data inspection
  * `01_audit.py` — Data quality audit (duplicates, UTC/IST timestamps, city spellings)
  * `02_clean_and_answer.py` — Cleaning pipeline, unit economics & 12 business questions
  * `03_experiment_analysis.py` — SRM, balance, Welch's t-tests & CIs, novelty check, observational daytime comparison
  * `app.py` — Interactive Streamlit + Plotly dashboard

---

## How to Run Locally
```bash
pip install -r requirements.txt
streamlit run app.py
