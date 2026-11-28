import os
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:8000")
TIMEOUT = 60  # cloud free tiers can be slow on the first request


def _headers():
    token = st.session_state.get("token")
    return {"Authorization": f"Bearer {token}"} if token else {}


def _request(method, path, **kwargs):
    """Returns (ok, data). On failure, data is an error message."""
    try:
        r = requests.request(
            method, f"{API_URL}{path}",
            headers=_headers(), timeout=TIMEOUT, **kwargs
        )
    except requests.RequestException:
        return False, "Cannot reach the server. Try again in a moment."
    try:
        body = r.json()
    except ValueError:
        body = {}
    if r.ok:
        return True, body
    return False, body.get("detail", f"Request failed ({r.status_code})")


def login(username, password):
    return _request("POST", "/login", json={"username": username, "password": password})


def signup(username, password):
    return _request("POST", "/signup", json={"username": username, "password": password})


def get(path, params=None):
    return _request("GET", path, params=params)


def post(path, data):
    return _request("POST", path, json=data)