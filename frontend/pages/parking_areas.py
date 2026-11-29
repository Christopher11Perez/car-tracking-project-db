import math

import pandas as pd
import pydeck as pdk
import streamlit as st

import api


PAGE_SIZE = 20
MAP_LAYER_ID = "parking_areas_layer"
BBOX_WIDGET_KEYS = (
    "parking_bbox_min_lon",
    "parking_bbox_min_lat",
    "parking_bbox_max_lon",
    "parking_bbox_max_lat",
)
TABLE_COLUMNS = [
    "parking_area_id",
    "name",
    "capacity",
    "created_at",
]

st.title("Parking Areas")

if "parking_areas_page" not in st.session_state:
    st.session_state.parking_areas_page = 0
if "active_parking_bbox" not in st.session_state:
    st.session_state.active_parking_bbox = None
if "parking_areas_map_revision" not in st.session_state:
    st.session_state.parking_areas_map_revision = 0
for widget_key in BBOX_WIDGET_KEYS:
    if widget_key not in st.session_state:
        st.session_state[widget_key] = None


def reset_bbox():
    st.session_state.active_parking_bbox = None
    st.session_state.parking_areas_page = 0
    st.session_state.parking_areas_map_revision += 1
    for widget_key in BBOX_WIDGET_KEYS:
        st.session_state[widget_key] = None


st.subheader("Filter by bounding box")
with st.form("parking_areas_bbox_form"):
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

st.button("Reset", on_click=reset_bbox, key="reset_parking_areas_bbox")

if apply_bbox:
    coordinates = (min_lon, min_lat, max_lon, max_lat)
    if any(coordinate is None for coordinate in coordinates):
        st.error("Enter all four bbox coordinates before applying the filter.")
    elif min_lon >= max_lon or min_lat >= max_lat:
        st.error("BBox minimum values must be less than the maximum values.")
    else:
        st.session_state.active_parking_bbox = coordinates
        st.session_state.parking_areas_page = 0
        st.session_state.parking_areas_map_revision += 1

st.subheader("Map")
active_bbox = st.session_state.active_parking_bbox
map_params = None
if active_bbox is not None:
    map_params = dict(
        zip(
            ("min_lon", "min_lat", "max_lon", "max_lat"),
            active_bbox,
        )
    )

ok, response = api.get(
    "/api/v1/parking-areas/map",
    params=map_params,
)

if not ok:
    st.error(response)
    st.stop()

if not isinstance(response, list):
    st.error("The map API returned an invalid parking areas response.")
    st.stop()

parking_areas = response
total_count = len(parking_areas)
page_count = max(1, math.ceil(total_count / PAGE_SIZE))
current_page = min(st.session_state.parking_areas_page, page_count - 1)
if current_page != st.session_state.parking_areas_page:
    st.session_state.parking_areas_page = current_page

if not parking_areas:
    if active_bbox is not None:
        st.info("No parking areas intersect the selected bounding box.")
    else:
        st.info("No parking areas found.")
else:
    features = []
    map_coordinates = []
    invalid_geometry = False

    for area in parking_areas:
        geometry = area.get("geom") if isinstance(area, dict) else None
        coordinates = (
            geometry.get("coordinates")
            if isinstance(geometry, dict)
            and geometry.get("type") == "Polygon"
            else None
        )

        if (
            not isinstance(coordinates, list)
            or not coordinates
            or any(not isinstance(ring, list) or not ring for ring in coordinates)
        ):
            invalid_geometry = True
            break

        for ring in coordinates:
            for point in ring:
                if (
                    not isinstance(point, list)
                    or len(point) < 2
                    or not isinstance(point[0], (int, float))
                    or not isinstance(point[1], (int, float))
                ):
                    invalid_geometry = True
                    break
                map_coordinates.append(point)
            if invalid_geometry:
                break

        if invalid_geometry:
            break

        features.append(
            {
                "type": "Feature",
                "geometry": geometry,
                "properties": {
                    "parking_area_id": area.get("parking_area_id"),
                    "name": area.get("name"),
                    "capacity": area.get("capacity"),
                },
            }
        )

    if invalid_geometry or not features:
        st.error("The map API returned invalid parking area geometry.")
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
                    "GeoJsonLayer",
                    data={"type": "FeatureCollection", "features": features},
                    id=MAP_LAYER_ID,
                    pickable=True,
                    stroked=True,
                    filled=True,
                    get_fill_color=[30, 144, 255, 90],
                    get_line_color=[0, 80, 180, 220],
                    line_width_min_pixels=2,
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
                "html": "<b>{name}</b><br/>Capacity: {capacity}",
                "style": {"backgroundColor": "#222", "color": "white"},
            },
        )
        map_state = st.pydeck_chart(
            deck,
            height=600,
            selection_mode="single-object",
            on_select="rerun",
            key=f"parking_areas_map_{st.session_state.parking_areas_map_revision}",
            alt="Interactive map of parking areas",
        )

        selection = map_state.get("selection", map_state)
        selected_objects = selection.get("objects", {}).get(MAP_LAYER_ID, [])
        if selected_objects:
            selected_object = selected_objects[0]
            selected_properties = selected_object.get(
                "properties",
                selected_object,
            )
            if "parking_area_id" in selected_properties:
                id_col, capacity_col = st.columns(2)
                id_col.metric(
                    "Parking Area ID",
                    selected_properties["parking_area_id"],
                )
                capacity = selected_properties.get("capacity")
                capacity_col.metric(
                    "Capacity",
                    "Not specified" if capacity is None else capacity,
                )
        else:
            st.caption("Select a parking area on the map to see its details.")

st.subheader("Parking Areas Table")
if total_count == 0:
    st.dataframe(
        pd.DataFrame(columns=TABLE_COLUMNS),
        hide_index=True,
        width="stretch",
    )
else:
    st.caption(f"{total_count} parking area(s)")
    offset = current_page * PAGE_SIZE
    table_rows = [
        {column: area.get(column) for column in TABLE_COLUMNS}
        for area in parking_areas[offset:offset + PAGE_SIZE]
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
        st.session_state.parking_areas_page -= 1
        st.rerun()

with page_col:
    st.write(f"Page {current_page + 1} of {page_count}")

with next_col:
    if st.button("Next", disabled=current_page + 1 >= page_count):
        st.session_state.parking_areas_page += 1
        st.rerun()
