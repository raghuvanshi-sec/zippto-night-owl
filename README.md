# Zippto Night Owl — Data Analyst Challenge Submission

## Executive finding
Night demand has strong repeat behaviour (85.72%) and accounts for 16.89% of delivered orders since launch, but night contribution is **-₹21.52/order** versus **+₹97.17/order** during the day. Free delivery increased night order frequency by 14.85%, but did not significantly improve conversion or AOV and reduced contribution per assigned user. Recommendation: do not continue blanket free delivery; retain night operations selectively while fixing city-level economics.

## Reproduce
1. Create a Python 3.11+ environment.
2. Install: `pip install -r requirements.txt`.
3. Unzip `data/raw/zippto_night_owl_v1.1.zip` into `data/raw/` (the analysis script also extracts it automatically if the CSVs are absent).
4. Run: `python src/analyze.py`.
5. Run dashboard: `streamlit run dashboard/app.py`.

## Repository contents
- `data/raw/`: original challenge ZIP.
- `data/processed/`: cleaned order extracts, audit tables, unit economics, experiment results and bonus analyses.
- `src/analyze.py`: reproducible Python cleaning and analysis pipeline.
- `sql/answer_queries.sql`: PostgreSQL staging views and the 12 answer queries.
- `notebooks/`: notebook walkthrough.
- `dashboard/app.py`: Streamlit dashboard with city, hour-band, week and experiment-group filters plus order drill-down.
- `reports/`: PDF report and CFO memo.

## Definitions and methodology
- Night = 00:00–03:59 IST; day = all other hours. Launch starts 2026-09-28 00:00 IST.
- One order per `order_id`; mirrored app/legacy copies are deduplicated. `legacy_pos` timestamps are UTC and converted to IST; `app` timestamps are interpreted as IST.
- City aliases and trailing spaces are standardized to Bengaluru, Gurugram, Hyderabad and Mumbai.
- Negative `REFUNDED` rows ending in `-R` are linked to their base delivered order; refunds reduce net GMV and are measured separately in the refund-rate analysis.
- Net revenue = 22% × (GMV − discount) + delivery fee. Contribution = net revenue − rider cost − ₹7 packaging − night store cost.
- Night store costs include all 16 enabled stores for every calendar night from 28 Sep through 22 Nov (896 store-nights; zero-order store-nights: 0 in this dataset). Costs are allocated to each store-night's orders.
- Experiment outcomes use assigned users as the denominator for ITT conversion/frequency/margin. Customer-level Welch tests and 95% CIs are reported; AOV tests are conditional on active customers.

## Limitations
- The experiment is an eight-week readout; novelty decay is suggestive, not definitive.
- The signup-date balance check has a statistically detectable but tiny standardized difference (SMD ≈ 0.026); city balance is good.
- The four-week forecast is a simple linear trend from eight weekly observations, with no holiday or seasonality model.
- Dashboard is packaged to run locally. Publish it to Streamlit Community Cloud or another host to obtain a live public link.
