# pages/receptionist_dashboard.py
import streamlit as st
import pandas as pd
import sqlite3
from datetime import datetime

# import helpers you already have
from db_helpers import get_all_patients, add_patient, log_action
from encryption import encrypt_data

# --- Page Config ---
st.set_page_config(
    page_title="Receptionist Dashboard",
    page_icon="🧾",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Custom CSS ---
st.markdown("""
<style>
/* Hide Streamlit branding */
[data-testid="stSidebarNav"] {display: none !important;}

/* Hide dataframe download button for receptionist */
button[title="Download as CSV"] {
    display: none !important;
}

[data-testid="stElementToolbar"] {
    display: none !important;
}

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

/* Feature section cards */
.feature-card {
    background: white;
    padding: 1.8rem;
    border-radius: 10px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.08);
    margin-bottom: 1.5rem;
    border-top: 3px solid #667eea;
}

.feature-title {
    color: #667eea;
    font-size: 1.3rem;
    font-weight: 600;
    margin-bottom: 1rem;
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

/* Info boxes */
.info-box {
    background: #ede9fe;
    padding: 1rem;
    border-radius: 8px;
    border-left: 4px solid #667eea;
    margin: 1rem 0;
}

/* Success boxes */
.success-box {
    background: #dcfce7;
    padding: 1rem;
    border-radius: 8px;
    border-left: 4px solid #22c55e;
    margin: 1rem 0;
}

/* Warning boxes */
.warning-box {
    background: #fef3c7;
    padding: 1rem;
    border-radius: 8px;
    border-left: 4px solid #f59e0b;
    margin: 1rem 0;
}
</style>
""", unsafe_allow_html=True)

# --- Access Protection ---
if "logged_in" not in st.session_state or not st.session_state["logged_in"]:
    st.error("ACCESS DENIED! Please login first.")
    st.stop()

if st.session_state.get("role") != "receptionist":
    st.error("ACCESS DENIED! Receptionists only.")
    st.stop()

# --- Sidebar ---
with st.sidebar:
    st.markdown("### 🧾 Reception Panel")
    st.divider()
    
    
    if st.button("🏠 Dashboard Home", use_container_width=True, type="secondary", disabled=True):
        st.rerun()
    
    if st.button("🚪 Logout", use_container_width=True, type="primary"):
        log_action(st.session_state.get("user_id"), "receptionist", "logout", "User logged out")
        st.session_state.clear()
        st.switch_page("app.py")

# --- Header ---
st.markdown("""
<div class="dashboard-header">
    <h1>🧾 Receptionist Dashboard</h1>
    <p>Register patients and manage front-desk tasks • Sensitive fields protected • GDPR Compliant</p>
</div>
""", unsafe_allow_html=True)

# --- Stats cards ---
patients = get_all_patients()
total_patients = len(patients)
masked_count = total_patients

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("📊 Total Patients", total_patients)
with col2:
    st.metric("🛡️ Masked Records", masked_count)
with col3:
    st.metric("🔐 Access Level", "Limited")
with col4:
    st.metric("👤 Active Faculty", st.session_state.get("user_id", "N/A"))

st.divider()

# --- Session flags ---
if "show_masked_table" not in st.session_state:
    st.session_state.show_masked_table = False
if "last_mask_view_time" not in st.session_state:
    st.session_state.last_mask_view_time = None

# --- Tabs for organized layout ---
tab1, tab2, tab3 = st.tabs(["➕ Add Patient", "🔎 View Records", "✏️ Edit Patient"])

# ==========================================
# TAB 1: ADD NEW PATIENT
# ==========================================
with tab1:
    st.markdown('<p class="feature-title">➕ Register New Patient</p>', unsafe_allow_html=True)
    
    st.markdown("""
    <div class="info-box">
        <strong>ℹ️ Registration Notice:</strong> All patient data is encrypted and stored securely.
    </div>
    """, unsafe_allow_html=True)
    
    with st.form("reception_add_form", clear_on_submit=True):
        col_form1, col_form2 = st.columns(2)
        
        with col_form1:
            name = st.text_input("Patient Full Name *", placeholder="Enter full name")
            contact = st.text_input("Contact Number *", placeholder="Enter phone number")
        
        with col_form2:
            diagnosis = st.text_area("Diagnosis", placeholder="Patient Diagnose", height=100)
        
        st.markdown("---")
        
        col_btn1, col_btn2, col_btn3 = st.columns([2, 2, 4])
        
        with col_btn1:
            submit_btn = st.form_submit_button("✅ Register Patient", use_container_width=True, type="primary")
        
        with col_btn2:
            clear_btn = st.form_submit_button("🔄 Clear Form", use_container_width=True)
        
        if submit_btn:
            if not name.strip() or not contact.strip() or not diagnosis.strip():
                st.error("❌ All fields are required.")
            else:
                add_patient(name.strip(), contact.strip(), diagnosis.strip() if diagnosis else "")
                log_action(
                    st.session_state["user_id"], 
                    "receptionist", 
                    "add_patient", 
                    f"Added new patient: {name.strip()}"
                )
                st.markdown("""
                <div class="success-box">
                    ✅ Patient registered successfully! Data stored securely and encrypted.
                </div>
                """, unsafe_allow_html=True)
                st.rerun()
        
        if clear_btn:
            st.rerun()

# ==========================================
# TAB 2: VIEW MASKED RECORDS
# ==========================================
with tab2:
    st.markdown('<p class="feature-title">🔎 View Patient Records</p>', unsafe_allow_html=True)
    
    st.markdown("""
    <div class="warning-box">
        <strong>⚠️ Privacy Protection:</strong> Sensitive fields are masked as <code>******</code> for security.
    </div>
    """, unsafe_allow_html=True)
    
    col_view1, col_view2 = st.columns([2, 4])
    
    with col_view1:
        if st.button("👁️ View Patient List", use_container_width=True, type="primary"):
            st.session_state.show_masked_table = True
            st.session_state.last_mask_view_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            log_action(
                st.session_state["user_id"],
                "receptionist",
                "view_records",
                f"Viewed masked patient list"
            )
            st.rerun()
    
    with col_view2:
        if st.session_state.show_masked_table and st.session_state.last_mask_view_time:
            st.info(f"📅 Last viewed: {st.session_state.last_mask_view_time}")
    
    if st.session_state.show_masked_table:
        patients = get_all_patients()
        
        if len(patients) == 0:
            st.info("📭 No patient records available.")
        else:
            st.markdown("---")
            st.markdown(f"**Displaying {len(patients)} patient records:**")
            
            masked_rows = []
            for row in patients:
                masked_rows.append({
                    "ID": row[0],
                    "Name": "******",
                    "Contact": "******",
                    "Diagnosis": "******",
                    "Date": row[6]
                })
            
            df_masked = pd.DataFrame(masked_rows)
            st.dataframe(
                df_masked, 
                use_container_width=True, 
                height=400, 
                hide_index=True,
                column_config={
                    "ID": st.column_config.NumberColumn("ID", width="small"),
                    "Name": st.column_config.TextColumn("Name"),
                    "Contact": st.column_config.TextColumn("Contact"),
                    "Diagnosis": st.column_config.TextColumn("Diagnosis"),
                    "Date": st.column_config.TextColumn("Date", width="medium")
                }
            )
            
            st.markdown("""
            <div class="success-box">
                ✅ Records loaded successfully. All sensitive data is masked for privacy.
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown("""
            <div class="info-box">
                <strong>🔒 Security Note:</strong> Download functionality is disabled to protect patient privacy.
            </div>
            """, unsafe_allow_html=True)

# ==========================================
# TAB 3: EDIT PATIENT (BLIND EDITING)
# ==========================================
with tab3:
    st.markdown('<p class="feature-title">✏️ Edit Patient Information</p>', unsafe_allow_html=True)
    
    st.markdown("""
    <div class="info-box">
        <strong>ℹ️ Blind Edit Mode:</strong> Enter new values to update. Leave fields blank to keep existing data unchanged.
    </div>
    """, unsafe_allow_html=True)
    
    # Initialize form values in session state
    if "edit_id_value" not in st.session_state:
        st.session_state.edit_id_value = 1
    if "edit_name_value" not in st.session_state:
        st.session_state.edit_name_value = ""
    if "edit_contact_value" not in st.session_state:
        st.session_state.edit_contact_value = ""
    if "edit_diagnosis_value" not in st.session_state:
        st.session_state.edit_diagnosis_value = ""
    
    col_edit1, col_edit2 = st.columns([1, 2])
    
    with col_edit1:
        edit_id = st.number_input(
            "Patient ID to Edit *", 
            min_value=1, 
            step=1,
            value=st.session_state.edit_id_value,
            key="edit_id_input"
        )
    
    with col_edit2:
        st.markdown("**Update Instructions:**")
        st.caption("• Enter new values only for fields you want to change")
        st.caption("• Leave fields blank to preserve existing data")
    
    st.markdown("---")
    
    col_form1, col_form2 = st.columns(2)
    
    with col_form1:
        new_name = st.text_input(
            "New Name (optional)", 
            placeholder="Leave blank to skip",
            value=st.session_state.edit_name_value,
            key="edit_name_input"
        )
        new_contact = st.text_input(
            "New Contact (optional)", 
            placeholder="Leave blank to skip",
            value=st.session_state.edit_contact_value,
            key="edit_contact_input"
        )
    
    with col_form2:
        new_diagnosis = st.text_area(
            "New Diagnosis (optional)", 
            placeholder="Leave blank to skip",
            height=100,
            value=st.session_state.edit_diagnosis_value,
            key="edit_diagnosis_input"
        )
    
    st.markdown("---")
    
    col_update1, col_update2, col_update3 = st.columns([2, 2, 4])
    
    with col_update1:
        if st.button("💾 Update Patient", use_container_width=True, type="primary"):
            # Check patient exists
            conn = sqlite3.connect("is_project.db")
            cur = conn.cursor()
            cur.execute("SELECT patient_id FROM patients WHERE patient_id=?", (edit_id,))
            found = cur.fetchone()
            
            if not found:
                st.error(f"❌ Patient ID {edit_id} not found.")
                conn.close()
            else:
                updates = []
                params = []
                
                if new_name.strip():
                    updates.append("name=?")
                    params.append(encrypt_data(new_name.strip()))
                
                if new_contact.strip():
                    updates.append("contact=?")
                    params.append(encrypt_data(new_contact.strip()))
                
                if new_diagnosis.strip():
                    updates.append("diagnosis=?")
                    params.append(encrypt_data(new_diagnosis.strip()))
                
                if len(updates) == 0:
                    st.warning("⚠️ No changes provided. Enter new values to update.")
                    conn.close()
                else:
                    params.append(edit_id)
                    sql = f"UPDATE patients SET {', '.join(updates)} WHERE patient_id=?"
                    cur.execute(sql, params)
                    conn.commit()
                    conn.close()
                    
                    log_action(
                        st.session_state["user_id"], 
                        "receptionist", 
                        "edit_patient", 
                        f"Edited patient ID {edit_id} (blind edit)"
                    )
                    
                    st.markdown(f"""
                    <div class="success-box">
                        ✅ Patient ID {edit_id} updated successfully! Changes saved securely.
                    </div>
                    """, unsafe_allow_html=True)
                    
                    # Clear form values
                    st.session_state.edit_id_value = 1
                    st.session_state.edit_name_value = ""
                    st.session_state.edit_contact_value = ""
                    st.session_state.edit_diagnosis_value = ""
                    st.session_state.show_masked_table = False
                    
                    st.rerun()
    
    with col_update2:
        if st.button("🔄 Clear Form", use_container_width=True):
            st.session_state.edit_id_value = 1
            st.session_state.edit_name_value = ""
            st.session_state.edit_contact_value = ""
            st.session_state.edit_diagnosis_value = ""
            st.rerun()

st.divider()
st.caption("🔒 Receptionist Panel • Sensitive Fields Hidden • All Actions Logged • GDPR Compliant")