import streamlit as st
import hashlib
import sqlite3
from db_helpers import log_action

# --------------------------------------------------
# PAGE CONFIG
# --------------------------------------------------
st.set_page_config(
    page_title="Hospital Management System",
    page_icon="🏥",
    initial_sidebar_state="collapsed"  # Changed to collapsed for login page
)

# Hide Streamlit's default Pages navigation only
HIDE_PAGES_STYLE = """
<style>
[data-testid="stSidebarNav"] {display: none !important;}
</style>
"""
st.markdown(HIDE_PAGES_STYLE, unsafe_allow_html=True)


# -------------------------------
# Password hashing
# -------------------------------
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


# -------------------------------
# Validate login
# -------------------------------
def authenticate_user(username, password):
    conn = sqlite3.connect("is_project.db")
    cur = conn.cursor()
    hashed = hash_password(password)

    cur.execute(
        "SELECT user_id, role FROM users WHERE username=? AND password_hash=?",
        (username, hashed)
    )

    result = cur.fetchone()
    conn.close()
    return result


# -------------------------------
# LOGIN PAGE
# -------------------------------
def login_page():
    st.title("🏥 Hospital Management Login")

    st.markdown("#### 🔒 GDPR Compliance")

    with st.expander("📘 Why we need your consent? (GDPR Notice)"):
        st.write("""
        This system processes personal patient data including names, contact information, 
        and medical records.  
        
        Under GDPR law, users must consent to:
        - lawful processing of personal data  
        - secure handling of encrypted medical information  
        - audit logging of all actions (view, edit, anonymize)  
        
        By logging in, you acknowledge and agree to these conditions.
        """)

    # NEW: Consent checkbox
    consent = st.checkbox("I agree to the processing of data under GDPR policies")

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Login", type="primary"):
        if not consent:
            st.error("❌ You must agree to GDPR conditions before logging in.")
            return

        user = authenticate_user(username, password)
        
        if user:
            st.session_state["logged_in"] = True
            st.session_state["user_id"] = user[0]
            st.session_state["role"] = user[1]
            st.session_state["gdpr_consent"] = True  # store consent
            
            st.success("Login Successful!")
            st.rerun()
        else:
            st.error("Invalid username or password")



# -------------------------------
# MAIN ENTRY POINT
# -------------------------------
def main():
    if "logged_in" not in st.session_state:
        st.session_state["logged_in"] = False

    if not st.session_state["logged_in"]:
        login_page()
        return

    # After login → redirect based on role
    role = st.session_state["role"]
    log_action(
    st.session_state["user_id"], 
    role, 
    "login", 
    "User logged in with GDPR consent"
)

    # Auto-redirect based on role
    if role == "admin":
        st.switch_page("pages/admin_dashboard.py")
    elif role == "doctor":
        st.switch_page("pages/doctor_dashboard.py")
    elif role == "receptionist":
        st.switch_page("pages/receptionist_dashboard.py")
    


if __name__ == "__main__":
    main()