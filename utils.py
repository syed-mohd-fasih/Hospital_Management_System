import sqlite3
from datetime import datetime
import random
import string

DB_FILE = "is_project.db"


# ----------------------------------------------------
# Database connection helper
# ----------------------------------------------------
def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row  # return dict-like rows
    return conn


# ----------------------------------------------------
# Masking / Anonymization Functions
# ----------------------------------------------------
def anonymize_name(name:str):
    """Return ANON_4DIGITS (random)."""
    return "ANON_" + "".join(random.choices(string.digits, k=4))


def mask_contact(contact: str):
    """
    Keep only last 4 digits of contact.
    Input is raw text (e.g., 0321-6789012).
    """
    return "XXX-XXX-" + contact[-4:]





