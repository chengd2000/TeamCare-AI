import sqlite3
import pandas as pd
from datetime import datetime

DB_NAME = 'teamcare_data.db'

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS reports 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  date TEXT, name TEXT, personal_id TEXT, category TEXT, 
                  urgency INTEGER, confidence INTEGER, summary TEXT, 
                  action_item TEXT, original_text TEXT, 
                  status TEXT DEFAULT 'חדש', sentiment INTEGER DEFAULT 3,
                  history TEXT DEFAULT '', file_path TEXT DEFAULT '',
                  department TEXT DEFAULT 'כללי')''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS policies 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  title TEXT, content TEXT, uploaded_date TEXT,
                  updated_date TEXT)''')

    policy_columns = {
        column[1] for column in c.execute("PRAGMA table_info(policies)").fetchall()
    }
    if "updated_date" not in policy_columns:
        c.execute("ALTER TABLE policies ADD COLUMN updated_date TEXT")
    
    try:
        c.execute("ALTER TABLE reports ADD COLUMN department TEXT DEFAULT 'כללי'")
        conn.commit()
    except sqlite3.OperationalError:
        pass

    c.execute('''CREATE TABLE IF NOT EXISTS access_logs 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                  login_time TEXT, access_status TEXT, details TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS action_plans
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  department TEXT NOT NULL,
                  summary TEXT NOT NULL,
                  action_item TEXT NOT NULL,
                  due_date TEXT NOT NULL,
                  created_at TEXT NOT NULL,
                  status TEXT NOT NULL DEFAULT 'פתוחה')''')
    c.execute(
        "CREATE INDEX IF NOT EXISTS idx_reports_department_status "
        "ON reports (department, status)"
    )
    c.execute(
        "CREATE INDEX IF NOT EXISTS idx_action_plans_status_due_date "
        "ON action_plans (status, due_date)"
    )
    conn.commit()
    conn.close()

def save_to_db(entry):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    initial_history = f"[{entry['תאריך']}] פנייה נוצרה. סטטוס: חדש."
    dept = entry.get('מחלקה', entry.get('department', 'כללי'))
    
    c.execute("""INSERT INTO reports 
                  (date, name, personal_id, category, urgency, confidence, summary, action_item, original_text, sentiment, history, file_path, department) 
                  VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
              (entry['תאריך'], entry['שם'], entry['מספר אישי'], entry['קטגוריה'], 
               entry['דחיפות'], entry['רמת דיוק'], entry['תקציר'], entry['המלצה'], 
               entry['טקסט_מקור'], entry['sentiment'], initial_history, entry.get('file_path', ''), dept))
    conn.commit()
    conn.close()

def save_policy_to_db(title, content):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    upload_date = datetime.now().strftime("%d/%m/%Y %H:%M")
    c.execute("INSERT INTO policies (title, content, uploaded_date) VALUES (?, ?, ?)", (title, content, upload_date))
    conn.commit()
    conn.close()

def update_policy_in_db(policy_id, title, content):
    """Update an existing policy and its last-updated timestamp."""
    updated_date = datetime.now().strftime("%d/%m/%Y %H:%M")
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.execute(
            """UPDATE policies
               SET title = ?, content = ?, updated_date = ?
               WHERE id = ?""",
            (title, content, updated_date, policy_id),
        )
        return cursor.rowcount > 0

def delete_policy_from_db(policy_id):
    """Delete a policy by its database ID."""
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.execute("DELETE FROM policies WHERE id = ?", (policy_id,))
        return cursor.rowcount > 0

def load_all_policies():
    conn = sqlite3.connect(DB_NAME)
    try:
        df = pd.read_sql_query("SELECT * FROM policies", conn)
    except Exception:
        df = pd.DataFrame(
            columns=['id', 'title', 'content', 'uploaded_date', 'updated_date']
        )
    conn.close()
    return df

def update_status_with_note(report_id, new_status, manager_note):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT history FROM reports WHERE id = ?", (report_id,))
    res = c.fetchone()
    current_history = res[0] if res and res[0] else ""
    
    now = datetime.now().strftime("%d/%m/%Y %H:%M")
    new_entry = f"\n[{now}] סטטוס שונה ל: {new_status}. הערה: {manager_note}"
    updated_history = current_history + new_entry
    
    c.execute("UPDATE reports SET status = ?, history = ? WHERE id = ?", (new_status, updated_history, report_id))
    conn.commit()
    conn.close()

def load_all_reports():
    conn = sqlite3.connect(DB_NAME)
    df = pd.read_sql_query("SELECT * FROM reports", conn)
    conn.close()
    return df

def load_access_logs():
    conn = sqlite3.connect(DB_NAME)
    df = pd.read_sql_query("SELECT * FROM access_logs ORDER BY id DESC", conn)
    conn.close()
    return df

def save_action_plan(department, summary, action_item, due_date):
    """שומר תוכנית פעולה ארגונית ומחזיר את מזהה הרשומה."""
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.execute(
            """INSERT INTO action_plans
               (department, summary, action_item, due_date, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            (department, summary, action_item, due_date, created_at),
        )
        return cursor.lastrowid

def load_all_action_plans():
    """טוען את תוכניות הפעולה לפי מועד היעד הקרוב ביותר."""
    with sqlite3.connect(DB_NAME) as conn:
        return pd.read_sql_query(
            "SELECT * FROM action_plans ORDER BY due_date, id DESC", conn
        )

def update_action_plan_status(plan_id, new_status):
    """מעדכן סטטוס תוכנית פעולה ומציין אם נמצאה רשומה לעדכון."""
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.execute(
            "UPDATE action_plans SET status = ? WHERE id = ?",
            (new_status, plan_id),
        )
        return cursor.rowcount > 0

def load_department_feedback(department, open_only=True, include_names=False):
    """Load department feedback, optionally including names for internal redaction."""
    name_column = ", name" if include_names else ""
    query = f"""SELECT date, department, category, summary, original_text,
                      status, urgency, sentiment{name_column}
               FROM reports
               WHERE department = ?"""
    params = [department]
    if open_only:
        query += " AND status != ?"
        params.append("סגור")
    query += " ORDER BY id DESC"
    with sqlite3.connect(DB_NAME) as conn:
        return pd.read_sql_query(query, conn, params=params)