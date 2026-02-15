import streamlit as st
import pandas as pd
from db_helpers import (
    get_all_patients,
    add_patient,
    anonymize_row,
    log_action,
    preview_expired_patients, 
    apply_data_retention
)
from encryption import decrypt_data


# --- Page Config ---
st.set_page_config(
    page_title="Admin Dashboard",
    page_icon="🏥",
    initial_sidebar_state="expanded",
    layout="wide"
)


# --- Custom CSS ---
st.markdown("""
<style>
/* Hide Streamlit branding */
[data-testid="stSidebarNav"] {display: none !important;}

/* Dashboard header styling */
.dashboard-header {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    padding: 2rem;
    border-radius: 10px;
    color: white;
    margin-bottom: 2rem;
    box-shadow: 0 4px 6px rgba(0,0,0,0.1);
}

/* Card styling */
.stat-card {
    background: white;
    padding: 1.5rem;
    border-radius: 10px;
    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    border-left: 4px solid #667eea;
}

/* Button styling */
.stButton>button {
    border-radius: 8px;
    font-weight: 500;
    transition: all 0.3s ease;
}

/* Table styling */
.dataframe {
    font-size: 14px;
}

/* Section headers */
.section-header {
    color: #667eea;
    font-weight: 600;
    font-size: 1.2rem;
    margin-top: 2rem;
    margin-bottom: 1rem;
}
</style>
""", unsafe_allow_html=True)


# -------------------------
# Access Protection
# -------------------------
if "logged_in" not in st.session_state or not st.session_state["logged_in"]:
    st.error("ACCESS DENIED! Please login first.")
    st.stop()

if st.session_state["role"] != "admin":
    st.error("ACCESS DENIED! Admins only.")
    st.stop()


# -------------------------
# Sidebar
# -------------------------
with st.sidebar:
    st.markdown("### 🏥 Navigation")
    st.divider()
    
    if st.button("🏠 Dashboard Home", use_container_width=True,disabled=True):
        st.rerun()

    if st.button("📋 Audit Logs", use_container_width=True, type="secondary"):
        st.switch_page("pages/audit_logs.py")
    
    if st.button("🚪 Logout", use_container_width=True, type="primary"):
        log_action(st.session_state.get("user_id"), "receptionist", "logout", "User logged out")
        st.session_state.clear()
        st.switch_page("app.py")


# --- Initialize Session State ---
if "show_add_patient_modal" not in st.session_state:
    st.session_state.show_add_patient_modal = False

if "show_raw_data" not in st.session_state:
    st.session_state.show_raw_data = False


# --- Dashboard Header ---
st.markdown("""
<div class="dashboard-header">
    <h1>🏥 Admin Dashboard</h1>
    <p>Manage patient data securely with GDPR compliance</p>
</div>
""", unsafe_allow_html=True)


# -------------------------
# Statistics Card
# -------------------------
patients = get_all_patients()
total_patients = len(patients)

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("📊 Total Patients", total_patients)

with col2:
    st.metric("🔒 Encrypted Records", total_patients)

with col3:
    anonymized_count = sum(1 for p in patients if p[4] is not None)
    st.metric("🛡️ Anonymized", anonymized_count)

with col4:
    st.metric("👤 Active Admin", st.session_state.get("user_id", "N/A"))


st.divider()


# ==========================================
# ADD PATIENT BUTTON & MODAL
# ==========================================
col_btn, col_space = st.columns([1, 5])
with col_btn:
    if st.button("➕ Add New Patient", type="primary", use_container_width=True):
        st.session_state.show_add_patient_modal = True


# Modal Dialog for Adding Patient
if st.session_state.show_add_patient_modal:
    st.markdown("### 👤 Add New Patient")
    
    with st.form("add_patient_form", clear_on_submit=True):
        name = st.text_input("Patient Name", placeholder="Enter full name")
        contact = st.text_input("Contact Number", placeholder="Enter phone number")
        diagnosis = st.text_area("Diagnosis", placeholder="Enter diagnosis details")
        
        col1, col2 = st.columns(2)
        
        with col1:
            submit_btn = st.form_submit_button("✅ Add Patient", use_container_width=True)
        
        with col2:
            cancel_btn = st.form_submit_button("❌ Cancel", use_container_width=True)
        
        if submit_btn:
            if name.strip() == "" or contact.strip() == "" or diagnosis.strip() == "":
                st.error("All fields are required!")
            else:
                add_patient(name, contact, diagnosis)
                log_action(st.session_state["user_id"], "admin", "add_patient", f"Added: {name}")
                st.success(f"✅ Patient '{name}' added successfully!")
                st.session_state.show_add_patient_modal = False
                st.rerun()
        
        if cancel_btn:
            st.session_state.show_add_patient_modal = False
            st.rerun()


st.divider()


# ==========================================
# PATIENT DATA TABLE
# ==========================================
st.markdown("### 📋 Patient Records")

# Toggle button for Raw Data
col_toggle, col_export = st.columns([1, 5])

with col_toggle:
    if st.button(
        "🔓 Raw Data" if not st.session_state.show_raw_data else "🔒 Encrypted Data",
        type="secondary"
    ):
        st.session_state.show_raw_data = not st.session_state.show_raw_data
        st.rerun()


if len(patients) == 0:
    st.info("📭 No patient records found. Add your first patient!")
else:
    # Prepare data based on view mode
    if st.session_state.show_raw_data:
        # Show decrypted raw data
        decrypted_rows = []
        for row in patients:
            decrypted_rows.append({
                "ID": row[0],
                "Name": decrypt_data(row[1]),
                "Contact": decrypt_data(row[2]),
                "Diagnosis": decrypt_data(row[3]),
                "Anonymized Name": row[4] if row[4] else "Not Masked",
                "Masked Contact": row[5] if row[5] else "Not Masked",
                "Date": row[6]
            })
        df = pd.DataFrame(decrypted_rows)
        st.info("🔓 Showing decrypted raw data")
    else:
        # Show encrypted data with anonymized versions
        encrypted_rows = []
        for row in patients:
            encrypted_rows.append({
                "ID": row[0],
                "Encrypted Name": row[1][:20] + "...",  # Show partial encrypted
                "Encrypted Contact": row[2][:20] + "...",
                "Encrypted Diagnosis": row[3][:30] + "...",
                "Anonymized Name": row[4] if row[4] else "Not Masked",
                "Masked Contact": row[5] if row[5] else "Not Masked",
                "Date": row[6]
            })
        df = pd.DataFrame(encrypted_rows)
        st.info("🔒 Showing encrypted data with anonymized versions")
    
    # Display table
    st.dataframe(
        df,
        use_container_width=True,
        height=400,
        hide_index=True
    )


st.divider()



# --- GDPR RETENTION SECTION (place near anonymize/export block) ---
st.markdown("### ⏳ Data Retention (GDPR)")

# default retention days
if "retention_days" not in st.session_state:
    st.session_state["retention_days"] = 30

st.session_state["retention_days"] = st.number_input(
    "Retention period (days)",
    min_value=0, max_value=3650,
    value=st.session_state["retention_days"]
)

mode = st.radio("On expiry, do:", ( "delete"), index=0, horizontal=True)
st.write("Preview expired records and then apply. Deletion is irreversible — backup first.")

col_p1, col_p2 = st.columns([1,1])
with col_p1:
    if st.button("🔎 Preview Expired Records"):
        expired = preview_expired_patients(st.session_state["retention_days"])
        if not expired:
            st.success("No records have reached the retention cutoff.")
        else:
            # show a friendly preview of IDs + dates
            preview_rows = [{"ID": r[0], "Date Added": r[6], "Anonymized": r[4] is not None} for r in expired]
            st.dataframe(pd.DataFrame(preview_rows), use_container_width=True)
            st.warning(f"{len(expired)} records would be affected. Choose action carefully.")
# --- Initialize session state for confirmation ---
if "show_delete_confirm" not in st.session_state:
    st.session_state.show_delete_confirm = False

with col_p2:
    if st.button("⚠️ Apply Retention Now", type="primary"):
        if mode == "delete":
            # Show confirmation dialog instead of processing immediately
            st.session_state.show_delete_confirm = True
        
# --- Delete Confirmation Section ---
if st.session_state.show_delete_confirm and mode == "delete":
    st.markdown("""
    <div style="background: #fee2e2; padding: 1rem; border-radius: 8px; border-left: 4px solid #dc2626; margin: 1rem 0;">
        <strong>⚠️ WARNING:</strong> This will permanently delete patient records. This action cannot be undone!
    </div>
    """, unsafe_allow_html=True)
    
    col_confirm1, col_confirm2 = st.columns([2, 2])
    
    with col_confirm1:
        confirm_text = st.text_input("Type DELETE to confirm", key="delete_confirm_input")
    
    with col_confirm2:
        st.write("")  # Spacing
        col_btn1, col_btn2 = st.columns(2)
        
        with col_btn1:
            if st.button("✅ Confirm Delete", type="primary"):
                if confirm_text == "DELETE":
                    res = apply_data_retention(
                        st.session_state["retention_days"],
                        mode="delete",
                        acting_user_id=st.session_state["user_id"]
                    )
                    st.success(f"🗑️ Deleted {res['count']} expired records.")
                    st.session_state.show_delete_confirm = False
                    st.rerun()
                else:
                    st.error("❌ Type DELETE exactly to confirm deletion.")
        
        with col_btn2:
            if st.button("❌ Cancel"):
                st.session_state.show_delete_confirm = False
                st.rerun()




# ==========================================
# ANONYMIZATION SECTION
# ==========================================
col1, col2 = st.columns([2, 3])

with col1:
    st.markdown("### 🛡️ Anonymize Patient Data")
    
    patient_id = st.number_input(
        "Enter Patient ID",
        min_value=1,
        step=1,
        help="Enter the ID of the patient to anonymize"
    )
    
    if st.button("🔐 Mask This Patient", type="primary", use_container_width=True):
        success = anonymize_row(patient_id)
        if success:
            log_action(st.session_state["user_id"], "admin", "anonymize", f"ID {patient_id}")
            st.success(f"✅ Patient ID {patient_id} masked successfully!")
            st.rerun()
        else:
            st.error("❌ Invalid Patient ID!")

with col2:
    st.markdown("### 📤 Export Data")
    st.write("Download patient records in CSV format")
    
    if st.session_state.show_raw_data and len(patients) > 0:
        csv = pd.DataFrame(decrypted_rows).to_csv(index=False).encode("utf-8")
    elif len(patients) > 0:
        csv = pd.DataFrame(encrypted_rows).to_csv(index=False).encode("utf-8")
    else:
        csv = b""
    
    if st.download_button(
        "📥 Download CSV",
        csv,
        "patients_export.csv",
        "text/csv",
        use_container_width=True,
        disabled=len(patients) == 0
    ):
        # Log the export action
        data_type = "raw data" if st.session_state.show_raw_data else "encrypted data"
        log_action(
            st.session_state["user_id"], 
            st.session_state["role"], 
            "export_data", 
            f"Exported {len(patients)} patient records ({data_type})"
        )


st.divider()
st.caption("🔒 Admin Panel • GDPR Compliant • CIA Triad Focused • Secure Healthcare Management")