import streamlit as st
import pandas as pd
from db_helpers import get_all_patients, log_action
from encryption import decrypt_data

# -------------------------
# PAGE CONFIG
# -------------------------
st.set_page_config(
    page_title="Doctor Dashboard",
    page_icon="🩺",
    initial_sidebar_state="expanded",
    layout="wide"
)

# -------------------------
# CUSTOM CSS
# -------------------------
st.markdown("""
<style>
/* Hide Streamlit branding */
[data-testid="stSidebarNav"] {display: none !important;}

/* Hide dataframe download button for doctors */
button[title="Download as CSV"] {
    display: none !important;
}

[data-testid="stElementToolbar"] {
    display: none !important;
}

/* Dashboard header styling */
.dashboard-header {
    background: linear-gradient(135deg, #0ea5e9 0%, #2563eb 100%);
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
    border-left: 4px solid #0ea5e9;
}

/* Feature section cards */
.feature-card {
    background: white;
    padding: 1.8rem;
    border-radius: 10px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.08);
    margin-bottom: 1.5rem;
    border-top: 3px solid #0ea5e9;
}

.feature-title {
    color: #0ea5e9;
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
    background: #e0f2fe;
    padding: 1rem;
    border-radius: 8px;
    border-left: 4px solid #0ea5e9;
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
</style>
""", unsafe_allow_html=True)

# -------------------------
# ACCESS CONTROL
# -------------------------
if "logged_in" not in st.session_state or not st.session_state["logged_in"]:
    st.error("ACCESS DENIED! Please login first.")
    st.stop()

if st.session_state["role"] != "doctor":
    st.error("ACCESS DENIED! Doctors only.")
    st.stop()

# -------------------------
# SIDEBAR
# -------------------------
with st.sidebar:
    st.markdown("### 🩺 Doctor Panel")
    st.divider()
    
    

    if st.button("🏠 Dashboard Home", use_container_width=True, type="secondary", disabled=True):
        st.rerun()

    if st.button("🚪 Logout", use_container_width=True, type="primary"):
        log_action(st.session_state["user_id"], "doctor", "logout", "Doctor logged out")
        st.session_state.clear()
        st.switch_page("app.py")

# -------------------------
# HEADER
# -------------------------
st.markdown("""
<div class="dashboard-header">
    <h1>🩺 Doctor Dashboard</h1>
    <p>Access anonymized patient data and diagnoses securely • GDPR Compliant</p>
</div>
""", unsafe_allow_html=True)

# -------------------------
# STAT CARDS
# -------------------------
patients = get_all_patients()
total_patients = len(patients)
masked_count = sum(1 for p in patients if p[4] is not None)

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("📊 Total Patients", total_patients)
with col2:
    st.metric("🛡️ Masked Records", masked_count)
with col3:
    st.metric("💊 Diagnoses Accessible", total_patients)
with col4:
    st.metric("👤 Active Doctor", st.session_state.get("user_id"))

st.divider()

# -------------------------
# TABS FOR ORGANIZED LAYOUT
# -------------------------
tab1, tab2, tab3 = st.tabs(["📋 View All Records", "🔍 Search Patient", "📄 Patient Details"])

# -------------------------
# TAB 1: VIEW ANONYMIZED DATA
# -------------------------
with tab1:
    st.markdown('<p class="feature-title">👁️ View Anonymized Patient Records</p>', unsafe_allow_html=True)
    
    st.markdown("""
    <div class="info-box">
        <strong>ℹ️ Privacy Notice:</strong> All patient identities are anonymized. Only diagnosis information is accessible.
    </div>
    """, unsafe_allow_html=True)
    
    col_btn1, col_btn2 = st.columns([2, 4])
    
    with col_btn1:
        if st.button("📊 Show Patient List", type="primary", use_container_width=True):
            log_action(st.session_state["user_id"], "doctor", "view_records", "Doctor viewed patient list")
            st.session_state.show_table = True
    
    with col_btn2:
        if st.session_state.get("show_table", False):
            if st.button("🔄 Refresh Data", use_container_width=True):
                st.session_state.show_table = True
                st.rerun()

    if st.session_state.get("show_table", False):
        if len(patients) == 0:
            st.info("📭 No records found in the system.")
        else:
            st.markdown("---")
            st.markdown(f"**Displaying {len(patients)} patient records:**")
            
            ana_rows = []
            for row in patients:
                ana_rows.append({
                    "ID": row[0],
                    "Anonymized Name": row[4] if row[4] else "ANON_UNKNOWN",
                    "Masked Contact": row[5] if row[5] else "XXX-XXX-XXXX",
                    "Diagnosis": decrypt_data(row[3]),
                    "Date": row[6]
                })

            df_ana = pd.DataFrame(ana_rows)
            
            # Display table WITHOUT download button
            st.dataframe(
                df_ana, 
                use_container_width=True, 
                height=400, 
                hide_index=True,
                column_config={
                    "ID": st.column_config.NumberColumn("ID", width="small"),
                    "Anonymized Name": st.column_config.TextColumn("Anonymized Name"),
                    "Masked Contact": st.column_config.TextColumn("Masked Contact"),
                    "Diagnosis": st.column_config.TextColumn("Diagnosis"),
                    "Date": st.column_config.TextColumn("Date", width="medium")
                }
            )
            
            st.markdown("""
            <div class="success-box">
                ✅ Data loaded successfully. All records are anonymized for privacy protection.
            </div>
            """, unsafe_allow_html=True)
            
            st.markdown("""
            <div class="info-box">
                <strong>🔒 Security Note:</strong> Download functionality is disabled to protect patient privacy.
            </div>
            """, unsafe_allow_html=True)

# -------------------------
# TAB 2: SEARCH PATIENT
# -------------------------
with tab2:
    st.markdown('<p class="feature-title">🔍 Search Patient Records</p>', unsafe_allow_html=True)
    
    st.markdown("""
    <div class="info-box">
        <strong>ℹ️ Search Scope:</strong> Search by anonymized name or diagnosis keywords only.
    </div>
    """, unsafe_allow_html=True)
    
    col_search1, col_search2 = st.columns([4, 1])
    
    with col_search1:
        search_term = st.text_input(
            "Enter search term",
            placeholder="Type anonymized name or diagnosis keyword...",
            label_visibility="collapsed"
        )
    
    with col_search2:
        search_button = st.button("🔍 Search", type="primary", use_container_width=True)

    if search_button:
        if not search_term:
            st.warning("⚠️ Please enter a search term.")
        else:
            log_action(
                st.session_state["user_id"],
                "doctor",
                "doctor_search",
                f"Searched for: {search_term}"
            )

            filtered = []
            for row in patients:
                anonymized = row[4] or "ANON_UNKNOWN"
                diagnosis = decrypt_data(row[3])

                if search_term.lower() in anonymized.lower() or search_term.lower() in diagnosis.lower():
                    filtered.append({
                        "ID": row[0],
                        "Anonymized Name": anonymized,
                        "Masked Contact": row[5],
                        "Diagnosis": diagnosis,
                        "Date": row[6]
                    })

            if filtered:
                st.markdown("---")
                st.markdown(f"""
                <div class="success-box">
                    ✅ Found <strong>{len(filtered)}</strong> matching records for: "<strong>{search_term}</strong>"
                </div>
                """, unsafe_allow_html=True)
                
                df_filtered = pd.DataFrame(filtered)
                st.dataframe(df_filtered, use_container_width=True, height=350, hide_index=True)
            else:
                st.warning(f"❌ No matching records found for: **{search_term}**")

# -------------------------
# TAB 3: VIEW PATIENT DETAILS
# -------------------------
with tab3:
    st.markdown('<p class="feature-title">📄 View Detailed Patient Information</p>', unsafe_allow_html=True)
    
    st.markdown("""
    <div class="info-box">
        <strong>ℹ️ Privacy Protected:</strong> Enter a patient ID to view their anonymized details.
    </div>
    """, unsafe_allow_html=True)
    
    col_id1, col_id2 = st.columns([3, 1])
    
    with col_id1:
        pid = st.number_input(
            "Patient ID",
            min_value=1,
            step=1,
            label_visibility="collapsed",
            placeholder="Enter Patient ID"
        )
    
    with col_id2:
        view_button = st.button("👁️ View Details", type="primary", use_container_width=True)

    if view_button:
        target = next((x for x in patients if x[0] == pid), None)

        if not target:
            st.error(f"❌ Patient ID **{pid}** not found in the system.")
        else:
            log_action(
                st.session_state["user_id"],
                "doctor",
                "doctor_view_patient_details",
                f"Viewed patient {pid}"
            )

            st.markdown("---")
            st.markdown(f"""
            <div class="success-box">
                ✅ Successfully retrieved details for Patient ID: <strong>{pid}</strong>
            </div>
            """, unsafe_allow_html=True)
            
            anonymized = target[4] or "ANON_UNKNOWN"
            masked_contact = target[5] or "XXX-XXX-XXXX"
            diagnosis = decrypt_data(target[3])

            # Display in a nice card format
            col_detail1, col_detail2 = st.columns(2)
            
            with col_detail1:
                st.markdown(f"""
                <div class="stat-card">
                    <h4>🆔 Patient ID</h4>
                    <p style="font-size: 1.2rem; font-weight: 600; color: #0ea5e9;">{pid}</p>
                </div>
                """, unsafe_allow_html=True)
                
                st.markdown(f"""
                <div class="stat-card">
                    <h4>👤 Anonymized Name</h4>
                    <p style="font-size: 1.2rem; font-weight: 600;">{anonymized}</p>
                </div>
                """, unsafe_allow_html=True)
            
            with col_detail2:
                st.markdown(f"""
                <div class="stat-card">
                    <h4>📞 Masked Contact</h4>
                    <p style="font-size: 1.2rem; font-weight: 600;">{masked_contact}</p>
                </div>
                """, unsafe_allow_html=True)
                
                st.markdown(f"""
                <div class="stat-card">
                    <h4>📅 Date</h4>
                    <p style="font-size: 1.2rem; font-weight: 600;">{target[6]}</p>
                </div>
                """, unsafe_allow_html=True)
            
            # Diagnosis in full width
            st.markdown(f"""
            <div class="stat-card" style="border-left: 4px solid #22c55e;">
                <h4>💊 Diagnosis</h4>
                <p style="font-size: 1.1rem; line-height: 1.6;">{diagnosis}</p>
            </div>
            """, unsafe_allow_html=True)

st.divider()
st.caption("🩺 Doctor Panel • GDPR Compliant • CIA Triad • Masked Identity • Diagnosis Access Allowed")