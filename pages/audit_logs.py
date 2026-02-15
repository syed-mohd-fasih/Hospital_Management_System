import streamlit as st
import pandas as pd
import sqlite3
from datetime import datetime, timedelta
from db_helpers import log_action
import plotly.express as px

  
# --- Page Config ---
st.set_page_config(
    page_title="Audit Logs",
    page_icon="📋",
    initial_sidebar_state="expanded",
    layout="wide"
)


# --- Custom CSS ---
st.markdown("""
<style>
/* Hide Streamlit branding */
[data-testid="stSidebarNav"] {display: none !important;}

/* Dashboard header styling */
.audit-header {
    background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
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
    border-left: 4px solid #f5576c;
}

/* Filter section */
.filter-section {
    background: #f8f9fa;
    padding: 1.5rem;
    border-radius: 10px;
    margin-bottom: 2rem;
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
</style>
""", unsafe_allow_html=True)


# --- Access Protection ---
if "logged_in" not in st.session_state or not st.session_state["logged_in"]:
    st.error("ACCESS DENIED! Please login first.")
    st.stop()

if st.session_state["role"] != "admin":
    st.error("ACCESS DENIED! Admins only.")
    st.stop()


# --- Sidebar ---
with st.sidebar:
    st.markdown("### 🏥 Navigation")
    st.divider()
    
    if st.button("🏠 Dashboard Home", use_container_width=True, type="secondary"):
        st.switch_page("pages/admin_dashboard.py")

    
    
    if st.button("📋 Audit Logs", use_container_width=True, disabled=True):
        st.rerun()
    
    if st.button("🚪 Logout", use_container_width=True, type="primary"):
        st.session_state.clear()
        st.switch_page("app.py")


# --- Helper Function: Get All Logs ---
def get_all_logs():
    """Fetch all audit logs from database"""
    conn = sqlite3.connect("is_project.db")
    cur = conn.cursor()
    cur.execute("""
        SELECT 
            al.log_id,
            al.user_id,
            u.username,
            al.role,
            al.action,
            al.details,
            al.timestamp
        FROM logs al
        LEFT JOIN users u ON al.user_id = u.user_id
        ORDER BY al.timestamp DESC
    """)
    logs = cur.fetchall()
    conn.close()
    return logs


# --- Helper Function: Get Logs Statistics ---
def get_log_stats():
    """Get statistics about audit logs"""
    conn = sqlite3.connect("is_project.db")
    cur = conn.cursor()
    
    # Total logs
    cur.execute("SELECT COUNT(*) FROM logs")
    total_logs = cur.fetchone()[0]
    
    # Logs today
    cur.execute("""
        SELECT COUNT(*) FROM logs 
        WHERE DATE(timestamp) = DATE('now')
    """)
    today_logs = cur.fetchone()[0]
    
    # Unique users
    cur.execute("SELECT COUNT(DISTINCT user_id) FROM logs")
    unique_users = cur.fetchone()[0]
    
    # Most common action
    cur.execute("""
        SELECT action, COUNT(*) as count 
        FROM logs 
        GROUP BY action 
        ORDER BY count DESC 
        LIMIT 1
    """)
    result = cur.fetchone()
    most_common_action = result[0] if result else "N/A"
    
    conn.close()
    return total_logs, today_logs, unique_users, most_common_action


# --- Dashboard Header ---
st.markdown("""
<div class="audit-header">
    <h1>📋 Audit Logs Dashboard</h1>
    <p>Track all system activities and maintain security compliance</p>
</div>
""", unsafe_allow_html=True)


# --- Statistics Cards ---
total_logs, today_logs, unique_users, most_common_action = get_log_stats()

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("📊 Total Logs", total_logs)

with col2:
    st.metric("📅 Today's Activity", today_logs)

with col3:
    st.metric("👥 Unique Users", unique_users)

with col4:
    st.metric("🔥 Most Common Action", most_common_action)


st.divider()


# --- Filter Section ---
st.markdown("### 🔍 Filter Logs")

# Initialize session state for filters
if "filter_role" not in st.session_state:
    st.session_state.filter_role = "All"
if "filter_action" not in st.session_state:
    st.session_state.filter_action = "All"
if "filter_date_range" not in st.session_state:
    st.session_state.filter_date_range = "All Time"

col1, col2, col3, col4 = st.columns(4)

with col1:
    role_filter = st.selectbox(
        "Role",
        ["All", "admin", "doctor", "receptionist"],
        key="role_select"
    )

with col2:
    action_filter = st.selectbox(
        "Action Type",
        ["All", "login", "add_patient", "anonymize", "view_records", "export_data"],
        key="action_select"
    )

with col3:
    date_filter = st.selectbox(
        "Time Range",
        ["All Time", "Today", "Last 7 Days", "Last 30 Days"],
        key="date_select"
    )

with col4:
    st.write("")  # Spacing
    st.write("")  # Spacing
    if st.button("🔄 Reset Filters", use_container_width=True):
        st.session_state.filter_role = "All"
        st.session_state.filter_action = "All"
        st.session_state.filter_date_range = "All Time"
        st.rerun()


st.divider()


# --- Fetch and Filter Logs ---
logs = get_all_logs()

if len(logs) == 0:
    st.info("📭 No audit logs found.")
else:
    # Convert to DataFrame
    df = pd.DataFrame(logs, columns=[
        "Log ID", "User ID", "Username", "Role", "Action", "Details", "Timestamp"
    ])
    
    # Apply filters
    filtered_df = df.copy()
    
    # Role filter
    if role_filter != "All":
        filtered_df = filtered_df[filtered_df["Role"] == role_filter]
    
    # Action filter
    if action_filter != "All":
        filtered_df = filtered_df[filtered_df["Action"] == action_filter]
    
    # Date filter
    if date_filter != "All Time":
        filtered_df["Timestamp"] = pd.to_datetime(filtered_df["Timestamp"])
        today = datetime.now()
        
        if date_filter == "Today":
            filtered_df = filtered_df[filtered_df["Timestamp"].dt.date == today.date()]
        elif date_filter == "Last 7 Days":
            week_ago = today - timedelta(days=7)
            filtered_df = filtered_df[filtered_df["Timestamp"] >= week_ago]
        elif date_filter == "Last 30 Days":
            month_ago = today - timedelta(days=30)
            filtered_df = filtered_df[filtered_df["Timestamp"] >= month_ago]
    
    # Display results count
    st.markdown(f"### 📄 Audit Logs ({len(filtered_df)} records)")
    
   # Export button
    col_export1, col_export2 = st.columns([5, 1])
    with col_export2:
        csv = filtered_df.to_csv(index=False).encode("utf-8")
        download_clicked = st.download_button(
            "📥 Export CSV",
            csv,
            f"audit_logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            "text/csv",
            use_container_width=True,
            key="download_logs"
        )
        
        # Log only when button is actually clicked
        if download_clicked:
            log_action(
                st.session_state["user_id"], 
                st.session_state["role"], 
                "export_data", 
                f"Exported {len(filtered_df)} Audit Logs."
            )
    # Display table with color coding
    def highlight_role(row):
        if row["Role"] == "admin":
            return ['background-color: #ffe6e6'] * len(row)
        elif row["Role"] == "doctor":
            return ['background-color: #e6f3ff'] * len(row)
        elif row["Role"] == "receptionist":
            return ['background-color: #e6ffe6'] * len(row)
        return [''] * len(row)
    
    # Display with pagination
    st.dataframe(
        filtered_df,
        use_container_width=True,
        height=500,
        hide_index=True
    )
    
    # Summary statistics for filtered data
    st.markdown("### 📊 Filtered Data Summary")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("**Actions Breakdown**")
        action_counts = filtered_df["Action"].value_counts()
        for action, count in action_counts.items():
            st.write(f"• {action}: {count}")
    
    with col2:
        st.markdown("**Role Distribution**")
        role_counts = filtered_df["Role"].value_counts()
        for role, count in role_counts.items():
            st.write(f"• {role}: {count}")
    
    with col3:
        st.markdown("**Most Active Users**")
        user_counts = filtered_df["Username"].value_counts().head(5)
        for username, count in user_counts.items():
            st.write(f"• {username}: {count} actions")


st.divider()


# --- Charts ---
# ==============================================
# 📈 ACTIVITY CHARTS SECTION
# ==============================================
st.markdown("### 📈 Activity Analytics")

if len(filtered_df) > 0:
    filtered_df["Timestamp"] = pd.to_datetime(filtered_df["Timestamp"])

    # ---- Chart 1: Daily Activity Count ----
    daily_activity = (
        filtered_df
        .groupby(filtered_df["Timestamp"].dt.date)
        .size()
        .reset_index(name="Actions")
    )

    st.subheader("📅 Actions Per Day")

  

    fig1 = px.line(
        daily_activity,
        x="Timestamp",
        y="Actions",
        markers=True,
        title="Daily System Activity",
    )
    fig1.update_layout(
        xaxis_title="Date",
        yaxis_title="Number of Actions",
        template="plotly_white"
    )
    st.plotly_chart(fig1, use_container_width=True)

    st.divider()

    # ---- Chart 2: Action Type Distribution ----
    st.subheader("🔥 Action Type Distribution")

    action_counts = filtered_df["Action"].value_counts().reset_index()
    action_counts.columns = ["Action", "Count"]

    fig2 = px.bar(
        action_counts,
        x="Action",
        y="Count",
        text="Count",
        title="Most Performed Actions",
    )
    fig2.update_layout(template="plotly_white")
    st.plotly_chart(fig2, use_container_width=True)

    st.divider()

    # ---- Chart 3: Role-Based Activity ----
    st.subheader("👥 User Role Activity")

    role_counts = filtered_df["Role"].value_counts().reset_index()
    role_counts.columns = ["Role", "Count"]

    fig3 = px.pie(
        role_counts,
        values="Count",
        names="Role",
        title="Activity by User Role",
        hole=0.4
    )
    st.plotly_chart(fig3, use_container_width=True)

else:
    st.info("Not enough data to display charts.")


# --- Recent Activity Timeline ---
st.markdown("### ⏱️ Recent Activity (Last 10 Actions)")

if len(logs) > 0:
    recent_logs = logs[:10]
    
    for log in recent_logs:
        log_id, user_id, username, role, action, details, timestamp = log
        
        # Color code based on action
        if action == "login":
            icon = "🔓"
            color = "#4CAF50"
        elif action == "add_patient":
            icon = "➕"
            color = "#2196F3"
        elif action == "anonymize":
            icon = "🛡️"
            color = "#FF9800"
        elif action == "view_records":
            icon = "👁️"
            color = "#9C27B0"
        else:
            icon = "📝"
            color = "#607D8B"
        
        st.markdown(f"""
        <div style="background: white; padding: 1rem; border-radius: 8px; 
                    margin-bottom: 0.5rem; border-left: 4px solid {color};">
            <strong>{icon} {action.upper()}</strong> by <strong>{username}</strong> ({role})
            <br>
            <small style="color: #666;">{details} • {timestamp}</small>
        </div>
        """, unsafe_allow_html=True)


st.divider()
st.caption("🔒 Audit System • GDPR Compliant • Full Activity Tracking • Secure Healthcare Management")