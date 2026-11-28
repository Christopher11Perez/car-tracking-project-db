import streamlit as st

st.set_page_config(page_title="Car Tracking", page_icon="🚗", layout="wide")

if "token" not in st.session_state:
    st.session_state.token = None
    st.session_state.username = None

if st.session_state.token is None:
    pages = [st.Page("pages/login.py", title="Log in")]
else:
    pages = [st.Page("pages/home.py", title="Home", icon="🏠")]
    st.sidebar.write(f"Logged in as **{st.session_state.username}**")
    if st.sidebar.button("Log out"):
        st.session_state.token = None
        st.session_state.username = None
        st.rerun()

st.navigation(pages).run()