import math

import pydeck as pdk
import streamlit as st

import api


st.title("Vehicle Breadcrumb")

with st.form("vehicle_breadcrumb_form"):
    vehicle_id = st.number_input(
        "vehicle_id",
        min_value=1,
        value=1,
        step=1,
    )
    start_ts = st.text_input(
        "start_ts (RFC3339)",
        value="2025-01-01T00:00:00Z",
    )
    end_ts = st.text_input(
        "end_ts (RFC3339)",
        value="2025-01-02T00:00:00Z",
    )
    show_breadcrumb = st.form_submit_button("Show Breadcrumb")

if not show_breadcrumb:
    st.info("Enter a vehicle and time range to display its breadcrumb.")
    st.stop()

if not start_ts.strip() or not end_ts.strip():
    st.error("Both start_ts and end_ts are required.")
    st.stop()

ok, response = api.get(
    f"/api/v1/vehicles/{int(vehicle_id)}/breadcrumb",
    params={
        "start_ts": start_ts.strip(),
        "end_ts": end_ts.strip(),
    },
)

if not ok:
    message = str(response)
    if "multiple trips" in message.lower():
        st.error(
            "This time range overlaps multiple trips. "
            "Narrow the interval and try again."
        )
    else:
        st.error(message)
    st.stop()

if not isinstance(response, dict) or not isinstance(
    response.get("pings"),
    list,
):
    st.error("The breadcrumb API returned an invalid response.")
    st.stop()

pings = response["pings"]
trip_id = response.get("trip_id")
trip_column, count_column = st.columns(2)
trip_column.metric(
    "Trip ID",
    "No associated trip" if trip_id is None else trip_id,
)
count_column.metric("Pings", len(pings))

if not pings:
    st.info("No location pings found for this vehicle and time range.")
    st.stop()

path = []
markers = []
invalid_geometry = False

for index, ping in enumerate(pings):
    geometry = ping.get("geom") if isinstance(ping, dict) else None
    coordinates = (
        geometry.get("coordinates")
        if isinstance(geometry, dict)
        and geometry.get("type") == "Point"
        else None
    )
    if (
        not isinstance(coordinates, list)
        or len(coordinates) != 2
        or not all(
            isinstance(value, (int, float))
            and math.isfinite(value)
            for value in coordinates
        )
    ):
        invalid_geometry = True
        break

    longitude, latitude = coordinates
    path.append([longitude, latitude])
    if len(pings) == 1:
        role = "Start / End"
        color = [245, 190, 0, 255]
    elif index == 0:
        role = "Start"
        color = [30, 180, 70, 255]
    elif index == len(pings) - 1:
        role = "End"
        color = [220, 50, 50, 255]
    else:
        continue

    markers.append(
        {
            "position": [longitude, latitude],
            "role": role,
            "ping_id": ping.get("ping_id"),
            "ts": ping.get("ts"),
            "color": color,
        }
    )

if invalid_geometry:
    st.error("The breadcrumb API returned invalid point geometry.")
    st.stop()

longitudes = [point[0] for point in path]
latitudes = [point[1] for point in path]
min_longitude, max_longitude = min(longitudes), max(longitudes)
min_latitude, max_latitude = min(latitudes), max(latitudes)
span = max(
    max_longitude - min_longitude,
    max_latitude - min_latitude,
    0.0001,
)
zoom = max(2, min(16, math.log2(360 / span) - 1))

layers = []
if len(path) >= 2:
    layers.append(
        pdk.Layer(
            "PathLayer",
            data=[{"path": path}],
            id="vehicle_breadcrumb_path",
            get_path="path",
            get_color=[220, 70, 50, 230],
            width_min_pixels=4,
            pickable=False,
        )
    )
layers.append(
    pdk.Layer(
        "ScatterplotLayer",
        data=markers,
        id="vehicle_breadcrumb_markers",
        get_position="position",
        get_radius=90,
        radius_min_pixels=7,
        radius_max_pixels=18,
        get_fill_color="color",
        get_line_color=[20, 20, 20, 255],
        stroked=True,
        pickable=True,
        auto_highlight=True,
    )
)

deck = pdk.Deck(
    layers=layers,
    initial_view_state=pdk.ViewState(
        latitude=(min_latitude + max_latitude) / 2,
        longitude=(min_longitude + max_longitude) / 2,
        zoom=zoom,
    ),
    map_style=None,
    tooltip={
        "html": (
            "<b>{role}</b><br/>"
            "Ping ID: {ping_id}<br/>"
            "Timestamp: {ts}"
        ),
        "style": {"backgroundColor": "#222", "color": "white"},
    },
)
st.pydeck_chart(
    deck,
    height=600,
    alt="Vehicle breadcrumb trail from ordered location pings",
)
