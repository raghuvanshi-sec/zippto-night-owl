# Zippto Night Owl — Data Analyst Challenge Submission

> **End-to-end commercial, operational, and experimentation analysis of Zippto's late-night (00:00–03:59 IST) delivery rollout across four Indian metros — 316,981 clean delivered orders, 8 post-launch weeks (28 Sep – 22 Nov 2026), and a 42,000-user randomized free-delivery A/B test.**

---

## Executive Summary

Zippto's **Night Owl** service has proven **strong customer demand and operational reliability**, capturing **16.89%** of delivered orders since launch (`29,343` of `173,726`) with an **85.72% repeat rate** and **higher on-time delivery** than daytime (`80.31%` vs `66.58%`).

However, the channel is currently **contribution-negative at −₹21.52/order** (`−₹631,513` total loss) compared to **+₹97.17/order** during the day (`+₹14.03M` total contribution). Crucially, **every night order is variable-margin positive (+₹48.71/order before fixed store cost)** — losses are driven by **underutilized fixed night-store costs (`₹2.06M`)**, heavily concentrated in two cities.

Meanwhile, the **free-delivery A/B test** lifted night orders per assigned user by **+14.85%** over 8 weeks, but **did not significantly lift conversion or AOV**, **suffered severe novelty decay** (fading from `+36.57%` in Week 1 to `−0.03%` in Week 8), and **eroded margin by −₹19.17 per assigned user**.

> **Bottom-Line Recommendation:** **Discontinue blanket free delivery.** Retain Night Owl selectively — push **Bengaluru** and **Mumbai** past their fixed-cost break-even threshold, and restructure store coverage or pricing in **Gurugram** and **Hyderabad** before scaling further.

---

## Key Insights at a Glance

| Metric | Night (00:00–03:59 IST) | Day (04:00–23:59 IST) | Delta / Context |
| --- | ---: | ---: | --- |
| **Delivered orders (since launch)** | 29,343 (16.89%) | 144,383 (83.11%) | 173,726 total orders |
| **Average Order Value (GMV)** | ₹475.08 | ₹575.30 | −₹100.22 (−17.4%) |
| **On-time delivery rate** | **80.31%** | 66.58% | +13.73 pp better at night |
| **Refund rate (refunded GMV / GMV)** | 2.72% | 1.81% | +0.91 pp higher at night |
| **Repeat rate (≥2 night orders)** | **85.72%** | — | 7,687 of 8,968 night customers |
| **Net revenue / order** | ₹113.71 | ₹138.99 | −₹25.28 |
| **Rider cost / order** | ₹58.00 | ₹34.81 | +₹23.19 higher at night |
| **Contribution pre-fixed store cost** | **+₹48.71** | +₹97.17 | Variable-margin positive |
| **Fixed night store cost / order** | ₹70.23 | ₹0.00 | ₹2,060,800 total (896 store-nights) |
| **Final contribution / order** | **−₹21.52** | **+₹97.17** | Total night CM: **−₹631,513** |

---

## 1. The Fixed-Cost Concentration Problem (City-Level Economics)

All four cities carry an identical **₹515,200** fixed night-store cost (4 stores × 56 nights × ₹2,300/store-night). Because variable contribution per night order is roughly **+₹48–₹50**, each city needs approximately **10,400–10,800 night orders** over 8 weeks (~46–48 orders/store-night) to break even.

| City | Net GMV (All Hours) | Night Orders (% Share) | Fixed Store Cost / Order | Night CM / Order | Total Night CM (% of Loss) | Status |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| **Bengaluru** | ₹32,123,772 | 10,070 (34.3%) | ₹51.16 | **−₹1.77** | −₹17,816 (2.8%) | Near break-even (~97% of threshold) |
| **Mumbai** | ₹29,164,027 | 8,973 (30.6%) | ₹57.42 | **−₹9.41** | −₹84,422 (13.4%) | Close to break-even (~84% of threshold) |
| **Gurugram** | ₹17,017,373 | 5,239 (17.9%) | ₹98.34 | **−₹50.65** | −₹265,380 (42.0%) | Below 50% of threshold |
| **Hyderabad** | ₹16,815,853 | 5,061 (17.2%) | ₹101.80 | **−₹52.14** | −₹263,896 (41.8%) | Worst CM/order; below 50% of threshold |

**Key takeaway:** **Gurugram and Hyderabad generate just 35.1% of night orders but drive 83.8% of total night losses.** Consolidating dark-store coverage (e.g., running 2 hub stores per city instead of 4 overnight) in those two markets would immediately remove half of their fixed-cost burden and swing both cities toward profitability.

---

## 2. Free-Delivery A/B Experiment Readout

Intention-to-treat (ITT) evaluation across **42,000 assigned users** (`21,098` free delivery vs `20,902` control). City randomization is well balanced (χ² = 2.41, df = 3, p = 0.493); signup-date balance shows a negligible effect size (SMD = 0.026).

| Metric (ITT unless noted) | Free Delivery | Control | Difference | 95% CI | Welch p-value |
| --- | ---: | ---: | ---: | --- | ---: |
| **Any-order conversion** | 89.50% | 89.46% | +0.04 pp | −0.55 pp to +0.63 pp | 0.891 |
| **Night-order conversion** | 21.53% | 21.18% | +0.35 pp | −0.43 pp to +1.14 pp | 0.377 |
| **Total orders / assigned user** | 4.2006 | 4.0714 | +0.1292 | +0.0635 to +0.1949 | 1.15 × 10⁻⁴ |
| **Night orders / assigned user** | **0.7467** | **0.6501** | **+0.0966 (+14.85%)** | +0.0670 to +0.1262 | **1.66 × 10⁻¹⁰** |
| **Night AOV** *(active customers)* | ₹475.54 | ₹474.54 | +₹0.99 | — | — |
| **Night CM / order** | **−₹32.91** | −₹8.31 | −₹24.60 | — | — |
| **Night margin / assigned user** | **−₹24.58** | −₹5.41 | **−₹19.17** | −₹20.50 to −₹17.84 | **4.88 × 10⁻¹⁷⁴** |
| **Total margin / assigned user** | **₹311.97** | ₹326.13 | **−₹14.16** | −₹20.39 to −₹7.93 | **8.43 × 10⁻⁶** |

### Severe Novelty Decay Over 8 Weeks

The headline `+14.85%` lift masks a sharp week-over-week decline — by Week 8, the treatment effect had completely vanished:

| Week Start | Free Delivery Orders | Control Orders | Relative Lift |
| --- | ---: | ---: | ---: |
| 2026-09-28 (Wk 1) | 2,287 | 1,659 | **+36.57%** |
| 2026-10-05 (Wk 2) | 2,117 | 1,649 | +27.19% |
| 2026-10-12 (Wk 3) | 2,012 | 1,779 | +12.05% |
| 2026-10-19 (Wk 4) | 1,908 | 1,652 | +14.42% |
| 2026-10-26 (Wk 5) | 1,863 | 1,675 | +10.19% |
| 2026-11-02 (Wk 6) | 1,934 | 1,703 | +12.51% |
| 2026-11-09 (Wk 7) | 1,856 | 1,711 | +7.47% |
| 2026-11-16 (Wk 8) | 1,777 | 1,761 | **−0.03%** |

*Bootstrap 95% CI for cumulative relative lift: `+10.14%` to `+19.62%`.*

---

## 3. Additional Signals & Forecast

- **Daytime behavior check (observational):** Customers who placed at least one night order (`n = 8,968`) averaged **3.44 daytime orders**, compared to **3.97** for non-night customers (`n = 28,612`). This gap is descriptive (not causal), but warrants monitoring for potential daytime-to-night substitution.
- **4-week linear demand forecast:** Simple OLS trend over the 8 launch weeks projects a gradual softening in weekly night volume from **3,436** (Week 9) → **3,384** (Week 10) → **3,332** (Week 11) → **3,281** (Week 12).

---

## Strategic Recommendations

1. **End blanket free delivery immediately:** It fails to acquire new night customers (conversion `p = 0.377`), adds zero AOV lift, loses its frequency effect by Week 8, and destroys **₹19.17** of night margin per assigned user. If promotions are tested again, gate them behind **minimum basket thresholds (e.g., ≥₹550)** or target lapsed/high-LTV segments.
2. **Optimize store density in Gurugram & Hyderabad:** With both cities operating under 50% of break-even volume and accounting for **83.8%** of total night losses, consolidate overnight fulfillment into fewer hub stores to right-size fixed costs.
3. **Push Bengaluru & Mumbai over break-even:** Both cities are close (`~361` and `~1,758` additional orders over 8 weeks needed at current pre-fixed margins). Modest AOV expansion, reduced refund leakage (`2.72%` vs `1.81%` daytime), or targeted retention nudges can turn them profitable without adding fixed cost.
4. **Close the refund-rate gap:** Auditing late-night SKU stockouts, packaging quality, and rider handoffs could recoup ~0.9 pp of lost GMV.

---

## Data Quality & Cleaning Pipeline

Every analysis metric reconciles back to a single deterministic cleaning audit (`data/processed/data_quality_audit.csv`):

| Pipeline Stage | Rows | Action / Finding |
| --- | ---: | --- |
| Raw order rows | 340,249 | Starting dataset (16 weeks) |
| Duplicate rows removed | −3,702 | Deduplicated by `order_id` (1,133 exact duplicates + mirrored app/legacy records) |
| Unique `order_id`s | 336,547 | One canonical record per order |
| Test orders removed | −900 | Excluded `is_test = true` after deduplication |
| Non-delivered orders excluded | −18,666 | Filtered to delivered orders only |
| **Clean delivered orders (all 16 weeks)** | **316,981** | **173,726** since launch (28 Sep 2026) |

- **Timestamp normalization:** `102,224` raw `legacy_pos` rows (`101,137` unique) converted from **UTC to IST**; `238,025` `app` rows interpreted as IST.
- **City standardization:** `13` raw spellings and whitespace variants mapped to `Bengaluru`, `Gurugram`, `Hyderabad`, and `Mumbai` (`102,359` raw rows normalized).
- **Refund linking:** All `10,005` unique negative `REFUNDED` rows (ending in `-R`) linked cleanly to their delivered base orders; refunds reduce net GMV and are tracked separately in the refund-rate calculation.

---

## Dashboard Preview

The interactive Streamlit dashboard (`dashboard/app.py`) uses **aggregate analysis outputs only** — no customer-level or order-level records are displayed.

### Overview & City Economics
![Dashboard Overview — KPIs and Net GMV by City](docs/screenshots/dashboard_overview.png)

### Free-Delivery Experiment Readout
![Dashboard — Free-Delivery Experiment Summary and Hypothesis Tests](docs/screenshots/dashboard_experiment.png)

### Weekly Lift Trend & Four-Week Forecast
![Dashboard — Weekly Experiment Lift Trend and Demand Forecast](docs/screenshots/dashboard_weekly_and_forecast.png)

### Data Quality Audit & Business Q&A
![Dashboard — Data Quality Audit and Answers to 12 Business Questions](docs/screenshots/dashboard_audit_and_qa.png)

---

## How to Reproduce

1. **Create a Python 3.11+ environment** and activate it.
2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
3. **Prepare source data:** Place the source dataset in the local raw data directory (excluded from version control).
4. **Run the cleaning & analysis pipeline:**
   ```bash
   python src/analyze.py
   ```
5. **Rebuild PDF reports *(optional)*:**
   ```bash
   python src/build_reports.py
   ```
6. **Launch the interactive Streamlit dashboard:**
   ```bash
   streamlit run dashboard/app.py
   ```

---

## Repository Structure

| Path | Description |
| --- | --- |
| `src/analyze.py` | End-to-end reproducible Python cleaning, unit economics, A/B testing, and forecasting pipeline |
| `src/build_reports.py` | Generates the executive PDF report and one-page CFO memo |
| `sql/answer_queries.sql` | PostgreSQL staging views and the 12 challenge answer queries |
| `dashboard/app.py` | Streamlit dashboard with city and hour-band filters over aggregate outputs |
| `notebooks/Zippto_Night_Owl_Analysis.ipynb` | Exploratory notebook walkthrough |
| `reports/` | `Zippto_Night_Owl_Analysis_Report.pdf` and `CFO_Memo_One_Page.pdf` |
| `data/processed/` | Aggregate unit economics, experiment tables, data quality audit, and forecast CSVs |
| `docs/screenshots/` | Dashboard preview screenshots used in this README |

---

## Methodology & Financial Definitions

- **Time windows:** Night = `00:00–03:59 IST`; Day = `04:00–23:59 IST`. Launch start = `2026-09-28 00:00 IST`.
- **Net revenue:** `22% × (GMV − discount) + delivery fee`.
- **Contribution margin:** `net revenue − rider cost − ₹7 packaging − allocated night store cost`.
- **Fixed store-cost allocation:** All `16` night-enabled stores × `56` calendar nights (`896` store-nights, `0` zero-order store-nights) allocated evenly across each store-night's delivered orders.
- **Experiment statistics:** ITT denominators use all assigned users; customer-level Welch t-tests and 95% CIs are reported for mean differences; cumulative relative lift uses a bootstrap 95% CI. AOV comparisons are conditional on active customers.

---

## Limitations

- **Experiment duration:** Eight weeks is informative but cannot definitively separate true long-term elasticity from novelty decay or seasonal shifts.
- **Balance check caveat:** While city balance is well aligned (`p = 0.493`), signup date shows a statistically detectable but practically negligible standardized mean difference (`SMD ≈ 0.026`).
- **Forecast simplicity:** The 4-week projection uses an OLS linear trend over 8 weekly points with no holiday, weather, or promotional seasonality controls.
- **Observational daytime comparison:** The gap in daytime order frequency between night and non-night customers is correlational, not causal.
- **Local dashboard hosting:** The Streamlit app is packaged for local execution using aggregate outputs only.
