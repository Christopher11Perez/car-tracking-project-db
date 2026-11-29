import math

import pandas as pd
import pydeck as pdk
import streamlit as st

import api


PAGE_SIZE = 20
MAP_LAYER_ID = "road_segments_layer"
BBOX_WIDGET_KEYS = (
    "road_bbox_min_lon",
    "road_bbox_min_lat",
    "road_bbox_max_lon",
    "road_bbox_max_lat",
)
TABLE_COLUMNS = [
    "road_segment_id",
    "street_name",
    "speed_limit",
    "created_at",
]

st.title("Road Segments")

if "road_segments_page" not in st.session_state:
    st.session_state.road_segments_page = 0
if "active_road_bbox" not in st.session_state:
    st.session_state.active_road_bbox = None
if "road_segments_map_revision" not in st.session_state:
    st.session_state.road_segments_map_revision = 0
for widget_key in BBOX_WIDGET_KEYS:
    if widget_key not in st.session_state:
        st.session_state[widget_key] = None


def reset_bbox():
    st.session_state.active_road_bbox = None
    st.session_state.road_segments_page = 0
    st.session_state.road_segments_map_revision += 1
    for widget_key in BBOX_WIDGET_KEYS:
        st.session_state[widget_key] = None


st.subheader("Filter by bounding box")
with st.form("road_segments_bbox_form"):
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

st.button("Reset", on_click=reset_bbox, key="reset_road_segments_bbox")

if apply_bbox:
    coordinates = (min_lon, min_lat, max_lon, max_lat)
    if any(coordinate is None for coordinate in coordinates):
        st.error("Enter all four bbox coordinates before applying the filter.")
    elif min_lon >= max_lon or min_lat >= max_lat:
        st.error("BBox minimum values must be less than the maximum values.")
    else:
        st.session_state.active_road_bbox = coordinates
        st.session_state.road_segments_page = 0
        st.session_state.road_segments_map_revision += 1

st.subheader("Map")
active_bbox = st.session_state.active_road_bbox
map_params = None
if active_bbox is not None:
    map_params = dict(
        zip(
            ("min_lon", "min_lat", "max_lon", "max_lat"),
            active_bbox,
        )
    )

ok, response = api.get(
    "/api/v1/road-segments/map",
    params=map_params,
)

if not ok:
    st.error(response)
    st.stop()

if not isinstance(response, list):
    st.error("The map API returned an invalid road segments response.")
    st.stop()

road_segments = response
total_count = len(road_segments)
page_count = max(1, math.ceil(total_count / PAGE_SIZE))
current_page = min(st.session_state.road_segments_page, page_count - 1)
if current_page != st.session_state.road_segments_page:
    st.session_state.road_segments_page = current_page

if not road_segments:
    if active_bbox is not None:
        st.info("No road segments intersect the selected bounding box.")
    else:
        st.info("No road segments found.")
else:
    features = []
    map_coordinates = []
    invalid_geometry = False

    for road in road_segments:
        geometry = road.get("geom") if isinstance(road, dict) else None
        coordinates = (
            geometry.get("coordinates")
            if isinstance(geometry, dict)
            and geometry.get("type") == "LineString"
            else None
        )

        if not isinstance(coordinates, list) or len(coordinates) < 2:
            invalid_geometry = True
            break

        for point in coordinates:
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

        features.append(
            {
                "type": "Feature",
                "geometry": geometry,
                "properties": {
                    "road_segment_id": road.get("road_segment_id"),
                    "street_name": road.get("street_name"),
                    "speed_limit": road.get("speed_limit"),
                },
            }
        )

    if invalid_geometry or not features:
        st.error("The map API returned invalid road segment geometry.")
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
                    filled=False,
                    get_line_color=[220, 70, 50, 220],
                    line_width_min_pixels=3,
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
                "html": "<b>{street_name}</b><br/>Speed limit: {speed_limit} km/h",
                "style": {"backgroundColor": "#222", "color": "white"},
            },
        )
        map_state = st.pydeck_chart(
            deck,
            height=600,
            selection_mode="single-object",
            on_select="rerun",
            key=f"road_segments_map_{st.session_state.road_segments_map_revision}",
            alt="Interactive map of road segments",
        )

        selection = map_state.get("selection", map_state)
        selected_objects = selection.get("objects", {}).get(MAP_LAYER_ID, [])
        if selected_objects:
            selected_object = selected_objects[0]
            selected_properties = selected_object.get(
                "properties",
                selected_object,
            )
            if "road_segment_id" in selected_properties:
                street_col, speed_col = st.columns(2)
                street_name = selected_properties.get("street_name")
                street_col.metric(
                    "Street Name",
                    street_name if street_name else "Not specified",
                )
                speed_limit = selected_properties.get("speed_limit")
                speed_col.metric(
                    "Speed Limit",
                    (
                        "Not specified"
                        if speed_limit is None
                        else f"{speed_limit} km/h"
                    ),
                )
        else:
            st.caption("Select a road segment on the map to see its details.")

st.subheader("Road Segments Table")
if total_count == 0:
    st.dataframe(
        pd.DataFrame(columns=TABLE_COLUMNS),
        hide_index=True,
        width="stretch",
    )
else:
    st.caption(f"{total_count} road segment(s)")
    offset = current_page * PAGE_SIZE
    table_rows = [
        {column: road.get(column) for column in TABLE_COLUMNS}
        for road in road_segments[offset:offset + PAGE_SIZE]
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
        st.session_state.road_segments_page -= 1
        st.rerun()

with page_col:
    st.write(f"Page {current_page + 1} of {page_count}")

with next_col:
    if st.button("Next", disabled=current_page + 1 >= page_count):
        st.session_state.road_segments_page += 1
        st.rerun()
