import math

import pandas as pd
import pydeck as pdk
import streamlit as st

import api


PAGE_SIZE = 20
MAP_LAYER_ID = "latest_vehicle_pings_layer"
BBOX_WIDGET_KEYS = (
    "latest_pings_bbox_min_lon",
    "latest_pings_bbox_min_lat",
    "latest_pings_bbox_max_lon",
    "latest_pings_bbox_max_lat",
)
TABLE_COLUMNS = [
    "vehicle_id",
    "plate_number",
    "ping_id",
    "ts",
    "speed_kph",
]

st.title("Latest Vehicle Pings")

if "latest_vehicle_pings_page" not in st.session_state:
    st.session_state.latest_vehicle_pings_page = 0
if "active_latest_pings_bbox" not in st.session_state:
    st.session_state.active_latest_pings_bbox = None
if "latest_vehicle_pings_map_revision" not in st.session_state:
    st.session_state.latest_vehicle_pings_map_revision = 0
for widget_key in BBOX_WIDGET_KEYS:
    if widget_key not in st.session_state:
        st.session_state[widget_key] = None


def reset_bbox():
    st.session_state.active_latest_pings_bbox = None
    st.session_state.latest_vehicle_pings_page = 0
    st.session_state.latest_vehicle_pings_map_revision += 1
    for widget_key in BBOX_WIDGET_KEYS:
        st.session_state[widget_key] = None


st.subheader("Filter by bounding box")
with st.form("latest_vehicle_pings_bbox_form"):
    min_lon_col, min_lat_col, max_lon_col, max_lat_col = st.columns(4)
    min_lon = min_lon_col.number_input(
        "min_lon",
        min_value=-180.0,
        max_value=180.0,
        value=None,
        format="%.6f",
        key=BBOX_WIDGET_KEYS[0],
    )
    min_lat = min_lat_col.number_input(
        "min_lat",
        min_value=-90.0,
        max_value=90.0,
        value=None,
        format="%.6f",
        key=BBOX_WIDGET_KEYS[1],
    )
    max_lon = max_lon_col.number_input(
        "max_lon",
        min_value=-180.0,
        max_value=180.0,
        value=None,
        format="%.6f",
        key=BBOX_WIDGET_KEYS[2],
    )
    max_lat = max_lat_col.number_input(
        "max_lat",
        min_value=-90.0,
        max_value=90.0,
        value=None,
        format="%.6f",
        key=BBOX_WIDGET_KEYS[3],
    )
    apply_bbox = st.form_submit_button("Apply BBox")

st.button(
    "Reset",
    on_click=reset_bbox,
    key="reset_latest_vehicle_pings_bbox",
)

if apply_bbox:
    coordinates = (min_lon, min_lat, max_lon, max_lat)
    if any(coordinate is None for coordinate in coordinates):
        st.error("Enter all four bbox coordinates before applying the filter.")
    elif min_lon >= max_lon or min_lat >= max_lat:
        st.error("BBox minimum values must be less than the maximum values.")
    else:
        st.session_state.active_latest_pings_bbox = coordinates
        st.session_state.latest_vehicle_pings_page = 0
        st.session_state.latest_vehicle_pings_map_revision += 1

st.subheader("Map")
active_bbox = st.session_state.active_latest_pings_bbox
map_params = None
if active_bbox is not None:
    map_params = dict(
        zip(
            ("min_lon", "min_lat", "max_lon", "max_lat"),
            active_bbox,
        )
    )

ok, response = api.get(
    "/api/v1/location-pings/latest",
    params=map_params,
)

if not ok:
    st.error(response)
    st.stop()

if not isinstance(response, list):
    st.error("The latest vehicle pings API returned an invalid response.")
    st.stop()

latest_pings = response
vehicle_ids = [ping.get("vehicle_id") for ping in latest_pings]
if len(vehicle_ids) != len(set(vehicle_ids)):
    st.error("The API returned more than one latest ping for a vehicle.")
    st.stop()

total_count = len(latest_pings)
page_count = max(1, math.ceil(total_count / PAGE_SIZE))
current_page = min(
    st.session_state.latest_vehicle_pings_page,
    page_count - 1,
)
if current_page != st.session_state.latest_vehicle_pings_page:
    st.session_state.latest_vehicle_pings_page = current_page

if not latest_pings:
    if active_bbox is not None:
        st.info("No latest vehicle pings intersect the selected bounding box.")
    else:
        st.info("No vehicle pings found.")
else:
    markers = []
    map_coordinates = []
    invalid_geometry = False

    for ping in latest_pings:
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
            or not isinstance(coordinates[0], (int, float))
            or not isinstance(coordinates[1], (int, float))
        ):
            invalid_geometry = True
            break

        longitude, latitude = coordinates
        map_coordinates.append(coordinates)
        markers.append(
            {
                "position": [longitude, latitude],
                "vehicle_id": ping.get("vehicle_id"),
                "plate_number": ping.get("plate_number"),
                "ping_id": ping.get("ping_id"),
                "ts": ping.get("ts"),
                "speed_kph": ping.get("speed_kph"),
                "heading_deg": ping.get("heading_deg"),
            }
        )

    if invalid_geometry or len(markers) != total_count:
        st.error("The latest vehicle pings API returned invalid point geometry.")
    else:
        longitudes = [point[0] for point in map_coordinates]
        latitudes = [point[1] for point in map_coordinates]
        min_longitude, max_longitude = min(longitudes), max(longitudes)
        min_latitude, max_latitude = min(latitudes), max(latitudes)
        span = max(
            max_longitude - min_longitude,
            max_latitude - min_latitude,
            0.0001,
        )
        zoom = max(2, min(16, math.log2(360 / span) - 1))

        deck = pdk.Deck(
            layers=[
                pdk.Layer(
                    "ScatterplotLayer",
                    data=markers,
                    id=MAP_LAYER_ID,
                    get_position="position",
                    get_radius=60,
                    radius_min_pixels=6,
                    radius_max_pixels=18,
                    get_fill_color=[30, 144, 255, 200],
                    get_line_color=[0, 60, 140, 255],
                    stroked=True,
                    pickable=True,
                    auto_highlight=True,
                )
            ],
            initial_view_state=pdk.ViewState(
                latitude=(min_latitude + max_latitude) / 2,
                longitude=(min_longitude + max_longitude) / 2,
                zoom=zoom,
            ),
            map_style=None,
            tooltip={
                "html": (
                    "<b>{plate_number}</b><br/>"
                    "Vehicle ID: {vehicle_id}<br/>"
                    "Speed: {speed_kph} km/h"
                ),
                "style": {"backgroundColor": "#222", "color": "white"},
            },
        )
        map_state = st.pydeck_chart(
            deck,
            height=600,
            selection_mode="single-object",
            on_select="rerun",
            key=(
                "latest_vehicle_pings_map_"
                f"{st.session_state.latest_vehicle_pings_map_revision}"
            ),
            alt="Interactive map of latest vehicle pings",
        )

        selection = map_state.get("selection", map_state)
        selected_objects = selection.get("objects", {}).get(MAP_LAYER_ID, [])
        if selected_objects:
            selected = selected_objects[0]
            details = [
                ("Vehicle ID", selected.get("vehicle_id")),
                ("Plate Number", selected.get("plate_number")),
                ("Ping ID", selected.get("ping_id")),
                ("Timestamp", selected.get("ts")),
                (
                    "Speed (km/h)",
                    (
                        "Not specified"
                        if selected.get("speed_kph") is None
                        else selected["speed_kph"]
                    ),
                ),
            ]
            detail_columns = st.columns(len(details))
            for column, (label, value) in zip(detail_columns, details):
                column.metric(
                    label,
                    "Not specified" if value is None else value,
                )
        else:
            st.caption("Select a marker to see its latest ping details.")

st.subheader("Latest Vehicle Pings Table")
if total_count == 0:
    st.dataframe(
        pd.DataFrame(columns=TABLE_COLUMNS),
        hide_index=True,
        width="stretch",
    )
else:
    st.caption(f"{total_count} latest vehicle ping(s)")
    offset = current_page * PAGE_SIZE
    table_rows = [
        {column: ping.get(column) for column in TABLE_COLUMNS}
        for ping in latest_pings[offset:offset + PAGE_SIZE]
    ]
    st.dataframe(
        table_rows,
        hide_index=True,
        width="stretch",
    )

previous_col, page_col, next_col = st.columns([1, 2, 1])

with previous_col:
    if st.button(
        "Previous",
        disabled=current_page == 0,
    ):
        st.session_state.latest_vehicle_pings_page -= 1
        st.rerun()

with page_col:
    st.write(f"Page {current_page + 1} of {page_count}")

with next_col:
    if st.button("Next", disabled=current_page + 1 >= page_count):
        st.session_state.latest_vehicle_pings_page += 1
        st.rerun()
