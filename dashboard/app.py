from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide")

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"

def load_csv(name):
    path = DATA / name
    if not path.exists():
        st.error(f"Missing required file: {path}")
        st.stop()
    return pd.read_csv(path)

st.title("Zippto Night Owl")
st.caption("Late-night grocery economics | Aggregate analysis | INR")

city = load_csv("city_net_gmv_since_launch.csv")
hourly = load_csv("unit_economics_hour_city.csv")
experiment = load_csv("experiment_summary.csv")
tests = load_csv("experiment_tests.csv")
weekly = load_csv("experiment_weekly.csv")
forecast = load_csv("bonus_4_week_forecast.csv")
daytime = load_csv("bonus_daytime_behavior.csv")
audit = load_csv("data_quality_audit.csv")
answers = load_csv("answers_with_queries.csv")

st.sidebar.header("Filters")
cities = sorted(city["city_clean"].dropna().unique())
selected_cities = st.sidebar.multiselect(
    "City", cities, default=cities
)

hours = sorted(hourly["hour_band"].dropna().unique())
selected_hours = st.sidebar.multiselect(
    "Hour band", hours, default=hours
)

city_view = city[city["city_clean"].isin(selected_cities)]
hour_view = hourly[
    hourly["city_clean"].isin(selected_cities)
    & hourly["hour_band"].isin(selected_hours)
]

if city_view.empty or hour_view.empty:
    st.warning("No data for the selected filters.")
    st.stop()

orders = int(city_view["orders"].sum())
net_gmv = float(city_view["net_gmv"].sum())
cm = float(hour_view["contribution"].sum())
cm_per_order = cm / hour_view["orders"].sum() if hour_view["orders"].sum() else 0

a, b, c, d = st.columns(4)
a.metric("Delivered orders", f"{orders:,}")
b.metric("Net GMV", f"₹{net_gmv:,.0f}")
c.metric("Contribution", f"₹{cm:,.0f}")
d.metric("Contribution / order", f"₹{cm_per_order:,.2f}")

st.subheader("City economics")
st.plotly_chart(
    px.bar(
        city_view,
        x="city_clean",
        y="net_gmv",
        title="Net GMV by city",
        labels={"city_clean": "City", "net_gmv": "Net GMV (₹)"}
    ),
    use_container_width=True
)

st.subheader("Hourly contribution economics")
st.plotly_chart(
    px.bar(
        hour_view,
        x="hour_band",
        y="cm_per_order",
        color="city_clean",
        barmode="group",
        title="Contribution margin per order by hour and city",
        labels={"hour_band": "Hour band", "cm_per_order": "CM / order (₹)"}
    ),
    use_container_width=True
)

st.subheader("Free-delivery experiment")
st.dataframe(experiment, use_container_width=True, hide_index=True)
st.dataframe(tests, use_container_width=True, hide_index=True)

st.subheader("Weekly experiment trend")
st.plotly_chart(
    px.line(
        weekly,
        x="week_start",
        y="lift_pct",
        markers=True,
        title="Free-delivery lift in night orders per assigned user",
        labels={"week_start": "Week", "lift_pct": "Lift (%)"}
    ),
    use_container_width=True
)

st.subheader("Four-week night demand forecast")
st.plotly_chart(
    px.line(
        forecast,
        x="forecast_week_index",
        y="forecast_night_orders",
        markers=True,
        title="Forecast night orders",
        labels={
            "forecast_week_index": "Forecast week",
            "forecast_night_orders": "Forecast orders"
        }
    ),
    use_container_width=True
)

st.subheader("Daytime behaviour")
st.dataframe(daytime, use_container_width=True, hide_index=True)

st.subheader("Data quality audit")
st.dataframe(audit, use_container_width=True, hide_index=True)

st.subheader("Answers to all 12 business questions")
st.dataframe(answers, use_container_width=True, hide_index=True)

st.caption(
    "Dashboard uses aggregate analysis outputs. "
    "No customer-level or order-level records are displayed."
)
