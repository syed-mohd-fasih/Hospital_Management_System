import streamlit as st
import os

def render_sidebar():
    role = st.session_state.get("role", "")

    with st.sidebar:
        st.header("Navigation")

        # MANUAL DASHBOARD BUTTONS - Only show the relevant one
        if role == "admin":
            if st.button("Admin Dashboard", use_container_width=True):
                st.switch_page("pages/admin_dashboard.py")

        elif role == "doctor":
            if st.button("Doctor Dashboard", use_container_width=True):
                st.switch_page("pages/doctor_dashboard.py")

        elif role == "receptionist":
            if st.button("Receptionist Dashboard", use_container_width=True):
                st.switch_page("pages/receptionist_dashboard.py")

        st.write("---")

        if st.button("Logout", use_container_width=True):
            st.session_state.clear()
            st.switch_page("app.py")