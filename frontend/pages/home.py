import streamlit as st

st.title("Home")
st.write(
    "Car Tracking brings vehicle activity together in one place. Explore "
    "parking areas and road segments, see recent vehicle locations, follow "
    "breadcrumb trails, and review daily ping activity. The app reads its "
    "data from PostgreSQL/PostGIS through the project API."
)

st.subheader("Explore")
sections = [
    ("Parking Areas", ":material/local_parking:", "pages/parking_areas.py"),
    ("Road Segments", ":material/alt_route:", "pages/road_segments.py"),
    (
        "Latest Vehicle Pings",
        ":material/location_on:",
        "pages/latest_vehicle_pings.py",
    ),
    ("Vehicle Breadcrumb", ":material/route:", "pages/vehicle_breadcrumb.py"),
    ("Daily Ping Count", ":material/bar_chart:", "pages/daily_ping_count.py"),
]
columns = st.columns(3)

for index, (label, icon, page) in enumerate(sections):
    with columns[index % len(columns)]:
        if st.button(
            label,
            icon=icon,
            key=f"home_section_{index}",
            use_container_width=True,
        ):
            st.switch_page(page)