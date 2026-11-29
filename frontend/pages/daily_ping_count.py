from datetime import datetime, time, timezone

import pandas as pd
import streamlit as st

import api


def get_daily_ping_counts(params):
    page_size = 20000
    offset = 0
    timestamps = []
    total_count = None

    while True:
        request_params = dict(params)
        request_params.update({
            "limit": str(page_size),
            "offset": str(offset),
        })

        ok, response = api.get(
            "/api/v1/location-pings",
            params=request_params,
        )

        if not ok:
            raise RuntimeError(str(response))

        if not isinstance(response, dict) or not isinstance(response.get("items"), list):
            raise RuntimeError("The location pings API returned an invalid response.")

        items = response["items"]

        if total_count is None:
            total_count = response.get("count")
            if not isinstance(total_count, int) or total_count < 0:
                raise RuntimeError("The location pings API returned an invalid count.")

        for item in items:
            if not isinstance(item, dict):
                raise RuntimeError("The location pings API returned an invalid data row.")

            timestamp = item.get("ts")
            if not isinstance(timestamp, str):
                raise RuntimeError("The location pings API returned an invalid timestamp.")
            timestamps.append(timestamp)

        if not items or offset + len(items) >= total_count:
            break

        offset += page_size

    if not timestamps:
        return []

    parsed_dates = pd.to_datetime(timestamps, utc=True, errors="coerce")
    if parsed_dates.isna().any():
        raise RuntimeError("The location pings API returned an invalid timestamp.")

    daily_counts = (
        pd.DataFrame({"date": parsed_dates.date})
        .groupby("date", as_index=False)
        .size()
        .rename(columns={"size": "ping_count"})
        .sort_values("date")
    )

    return [
        {
            "date": day.strftime("%Y-%m-%d"),
            "ping_count": int(ping_count),
        }
        for day, ping_count in zip(
            daily_counts["date"],
            daily_counts["ping_count"],
        )
    ]


st.title("Daily Ping Count")
st.write("Number of location pings registered per day.")
st.caption("Filters are optional.")

with st.form("daily_ping_count_form"):
    vehicle_id = st.number_input(
        "Vehicle ID (optional)",
        min_value=0,
        step=1,
        value=0,
    )
    start_col, end_col = st.columns(2)
    start_date = start_col.date_input("Start date", value=None)
    start_time = start_col.time_input("Start time", value=time(0, 0))
    end_date = end_col.date_input("End date", value=None)
    end_time = end_col.time_input("End time", value=time(23, 59))
    submitted = st.form_submit_button("Display Chart")

params = {}
if submitted:
    if vehicle_id > 0:
        params["vehicle_id"] = str(int(vehicle_id))

    if start_date is not None:
        start_ts = datetime.combine(start_date, start_time, tzinfo=timezone.utc)
        params["from_ts"] = start_ts.isoformat()

    if end_date is not None:
        end_ts = datetime.combine(end_date, end_time, tzinfo=timezone.utc)
        params["to_ts"] = end_ts.isoformat()

if "from_ts" in params and "to_ts" in params:
    if params["from_ts"] > params["to_ts"]:
        st.error("End timestamp must be later than start timestamp.")
        st.stop()

try:
    rows = get_daily_ping_counts(params)
except RuntimeError as error:
    st.error(str(error))
    st.stop()

if not rows:
    st.info("No location pings found for the selected filters.")
    st.stop()

daily_counts = pd.DataFrame(rows)
chart_data = daily_counts.assign(date=daily_counts["date"].astype(str))

total_pings = int(daily_counts["ping_count"].sum())
average_per_day = total_pings / len(daily_counts)

total_col, average_col, days_col = st.columns(3)
total_col.metric("Total Pings", f"{total_pings:,}")
average_col.metric("Average Pings / Day", f"{average_per_day:.1f}")
days_col.metric("Days", len(daily_counts))

st.subheader("Pings per Day")
st.bar_chart(
    chart_data,
    x="date",
    y="ping_count",
    width="stretch",
)

st.subheader("Daily Counts Table")
st.dataframe(
    daily_counts,
    hide_index=True,
    width="stretch",
)
