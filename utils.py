import requests
import os
import sqlite3
import streamlit as st
from datetime import date, datetime
from dotenv import load_dotenv 
import re

load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

UPLOAD_DIR = "uploads"

def save_uploaded_file(uploaded_file):
    """שומר את הקובץ שהועלה לתיקיית uploads ומחזיר את הנתיב"""
    if uploaded_file is not None:
        if not os.path.exists(UPLOAD_DIR):
            os.makedirs(UPLOAD_DIR)
        
        timestamp = datetime.now().strftime("%Y%md%H%M%S")
        file_path = os.path.join(UPLOAD_DIR, f"{timestamp}_{uploaded_file.name}")
        
        with open(file_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        return file_path
    return ""

def send_telegram_alert(message: str) -> bool:
    """Send an HTML Telegram alert and report whether Telegram accepted it."""
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        return False
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {"chat_id": TELEGRAM_CHAT_ID, "text": message, "parse_mode": "HTML"}
    try:
        response = requests.post(url, json=payload, timeout=10)
        response.raise_for_status()
        return True
    except requests.RequestException as e:
        st.error(f"שגיאה בשליחת טלגרם: {e}")
        return False

def log_access(status, details=""):
    conn = sqlite3.connect('teamcare_data.db')
    c = conn.cursor()
    now = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    c.execute("INSERT INTO access_logs (login_time, access_status, details) VALUES (?, ?, ?)", 
              (now, status, details))
    conn.commit()
    conn.close()

def read_attachment(file_path):
    """Return attachment bytes if the referenced file is still available."""
    if not isinstance(file_path, (str, os.PathLike)) or not file_path:
        return None
    if not os.path.exists(file_path):
        return None
    try:
        with open(file_path, "rb") as attachment:
            return attachment.read()
    except FileNotFoundError:
        return None


def summarize_action_plans(action_plans, today=None):
    """Count active and overdue plans using their ISO due dates."""
    today = today or date.today()
    active_count = 0
    overdue_count = 0
    for _, plan in action_plans.iterrows():
        if plan["status"] not in {"פתוחה", "בטיפול"}:
            continue
        active_count += 1
        try:
            due_date = date.fromisoformat(str(plan["due_date"]))
        except (TypeError, ValueError):
            continue
        if due_date < today:
            overdue_count += 1
    return active_count, overdue_count


def is_valid_employee_id(pid):
    """בודק אם מספר העובד תקין: 5 עד 8 ספרות."""
    if not isinstance(pid, str):
        return False

    pid = pid.strip()
    return bool(re.fullmatch(r'\d{5,8}', pid))

def validate_file_size(uploaded_file, max_mb=5):
    """בודק שגודל הקובץ לא עולה על המותר"""
    if uploaded_file is None:
        return True
    file_size_mb = uploaded_file.size / (1024 * 1024)
    return file_size_mb <= max_mb