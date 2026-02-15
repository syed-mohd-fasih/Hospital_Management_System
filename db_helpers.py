import sqlite3
from utils import  anonymize_name, mask_contact
from datetime import datetime,timedelta
from encryption import encrypt_data,decrypt_data




def _parse_date_string(dt_str):
    # Date format: "YYYY-MM-DD HH:MM:SS"
    return datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S")

def preview_expired_patients(retention_days):
    """
    Return list of rows that are older than retention_days (no modification).
    Each row is a tuple matching patients columns.
    """
    conn = get_connection()
    cur = conn.cursor()
    cutoff = datetime.now() - timedelta(days=retention_days)
    cur.execute("SELECT * FROM patients WHERE date_added IS NOT NULL")
    rows = cur.fetchall()
    conn.close()

    expired = []
    for r in rows:
        date_added = r[6]  
        if not date_added:
            continue
        try:
            dt = _parse_date_string(date_added)
        except Exception:
            continue
        if dt < cutoff:
            expired.append(r)
    return expired


def apply_data_retention(days: int, mode="anonymize", acting_user_id=None):
    print(days)
    
    cutoff = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
    
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT patient_id FROM patients WHERE date(date_added) < date(?)", (cutoff,))
    rows = cur.fetchall()

    affected_ids = [row[0] for row in rows]

    logs_to_save = []   # <── collect logs here

    for pid in affected_ids:
        
        if mode == "delete":
            cur.execute("DELETE FROM patients WHERE patient_id=?", (pid,))
            logs_to_save.append(("retention_delete", f"Deleted expired patient_id={pid}"))

        

    conn.commit()
    conn.close()   # <── VERY IMPORTANT (close before logging)

    # Now safely write logs
    for action, detail in logs_to_save:
        print("hi")
        log_action(acting_user_id, "admin", action, detail)

    return {
        "affected": affected_ids,
        "count": len(affected_ids)
    }





# -------------------------
# DB CONNECTION
# -------------------------
def get_connection():
    return sqlite3.connect("is_project.db", check_same_thread=False)



# -------------------------
# GET ALL PATIENTS
# -------------------------
def get_all_patients():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM patients")
    rows = cur.fetchall()
    conn.close()
    return rows



# -------------------------
# ADD NEW PATIENT
# (Encrypt before insert)
# -------------------------
def add_patient(name, contact, diagnosis):
    encrypted_name = encrypt_data(name)
    encrypted_contact = encrypt_data(contact)
    encrypted_diagnosis = encrypt_data(diagnosis)

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO patients (name, contact, diagnosis, anonymized_name, anonymized_contact, date_added)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        encrypted_name,
        encrypted_contact,
        encrypted_diagnosis,
        None,
        None,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))

    conn.commit()
    conn.close()



# -------------------------
# MASK / ANONYMIZE A PATIENT
# -------------------------
def anonymize_row(patient_id):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT name, contact FROM patients WHERE patient_id=?", (patient_id,))
    row = cur.fetchone()

    if not row:
        conn.close()
        return False

    decrypted_name = decrypt_data(row[0])
    decrypted_contact = decrypt_data(row[1])

    anon_name = anonymize_name(decrypted_name)
    masked_contact = mask_contact(decrypted_contact)

    cur.execute("""
        UPDATE patients
        SET anonymized_name=?, anonymized_contact=?
        WHERE patient_id=?
    """, (anon_name, masked_contact, patient_id))

    conn.commit()
    conn.close()
    return True



# -------------------------
# LOG USER ACTIONS
# -------------------------
def log_action(user_id, role, action, details=""):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO logs (user_id, role, action, timestamp, details)
        VALUES (?, ?, ?, ?, ?)
    """, (
        user_id,
        role,
        action,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        details
    ))

    conn.commit()
    conn.close()
