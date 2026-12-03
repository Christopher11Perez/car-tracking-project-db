import streamlit as st

st.set_page_config(page_title="Car Tracking", page_icon="🚗", layout="wide")

if "username" not in st.session_state:
    st.session_state.username = None

if st.session_state.username is None:
    pages = [st.Page("pages/login.py", title="Log in")]
else:
    pages = [
        st.Page("pages/home.py", title="Home", icon=":material/home:"),
        st.Page(
            "pages/parking_areas.py",
            title="Parking Areas",
            icon=":material/local_parking:",
        ),
        st.Page(
            "pages/road_segments.py",
            title="Road Segments",
            icon=":material/alt_route:",
        ),
        st.Page(
            "pages/latest_vehicle_pings.py",
            title="Latest Vehicle Pings",
            icon=":material/location_on:",
        ),
        st.Page(
            "pages/vehicle_breadcrumb.py",
            title="Vehicle Breadcrumb",
            icon=":material/route:",
        ),
        st.Page(
            "pages/daily_ping_count.py",
            title="Daily Ping Count",
            icon=":material/bar_chart:",
        ),
    ]
    st.sidebar.write(f"Logged in as **{st.session_state.username}**")
    if st.sidebar.button("Log out"):
        st.session_state.username = None
        st.rerun()

st.navigation(pages).run()