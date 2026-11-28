import streamlit as st
import api

st.title("🚗 Car Tracking")
tab_login, tab_signup = st.tabs(["Log in", "Sign up"])

with tab_login:
    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log in")
    if submitted:
        if not username or not password:
            st.error("Enter your username and password.")
        else:
            with st.spinner("Logging in..."):
                ok, data = api.login(username, password)
            if ok:
                st.session_state.token = data["access_token"]
                st.session_state.username = username
                st.rerun()
            else:
                st.error(data)

with tab_signup:
    with st.form("signup_form"):
        new_user = st.text_input("Choose a username")
        new_pass = st.text_input("Choose a password", type="password")
        confirm = st.text_input("Confirm password", type="password")
        created = st.form_submit_button("Create account")
    if created:
        if not new_user or not new_pass:
            st.error("Fill in all fields.")
        elif len(new_pass) < 8:
            st.error("Password must be at least 8 characters.")
        elif new_pass != confirm:
            st.error("Passwords don't match.")
        else:
            with st.spinner("Creating account..."):
                ok, data = api.signup(new_user, new_pass)
            if ok:
                st.success("Account created. You can now log in.")
            else:
                st.error(data)