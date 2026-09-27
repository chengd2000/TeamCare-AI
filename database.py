# import sqlite3
# import pandas as pd
# from datetime import datetime

# DB_NAME = 'teamcare_data.db'

# def init_db():
#     conn = sqlite3.connect(DB_NAME)
#     c = conn.cursor()
#     c.execute('''CREATE TABLE IF NOT EXISTS reports 
#                   (id INTEGER PRIMARY KEY AUTOINCREMENT, 
#                    date TEXT, name TEXT, personal_id TEXT, category TEXT, 
#                    urgency INTEGER, confidence INTEGER, summary TEXT, 
#                    action_item TEXT, original_text TEXT, 
#                    status TEXT DEFAULT 'חדש', sentiment INTEGER DEFAULT 3,
#                    history TEXT DEFAULT '', file_path TEXT DEFAULT '')''')
#     c.execute('''CREATE TABLE IF NOT EXISTS access_logs 
#                   (id INTEGER PRIMARY KEY AUTOINCREMENT, 
#                    login_time TEXT, access_status TEXT, details TEXT)''')
#     conn.commit()
#     conn.close()

# def save_to_db(entry):
#     conn = sqlite3.connect(DB_NAME)
#     c = conn.cursor()
#     initial_history = f"[{entry['תאריך']}] פנייה נוצרה. סטטוס: חדש."
#     c.execute("""INSERT INTO reports 
#                   (date, name, personal_id, category, urgency, confidence, summary, action_item, original_text, sentiment, history, file_path) 
#                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
#               (entry['תאריך'], entry['שם'], entry['מספר אישי'], entry['קטגוריה'], 
#                entry['דחיפות'], entry['רמת דיוק'], entry['תקציר'], entry['המלצה'], 
#                entry['טקסט_מקור'], entry['sentiment'], initial_history, entry.get('file_path', '')))
#     conn.commit()
#     conn.close()

# def update_status_with_note(report_id, new_status, manager_note):
#     conn = sqlite3.connect(DB_NAME)
#     c = conn.cursor()
#     c.execute("SELECT history FROM reports WHERE id = ?", (report_id,))
#     res = c.fetchone()
#     current_history = res[0] if res and res[0] else ""
    
#     now = datetime.now().strftime("%d/%m/%Y %H:%M")
#     new_entry = f"\n[{now}] סטטוס שונה ל: {new_status}. הערה: {manager_note}"
#     updated_history = current_history + new_entry
    
#     c.execute("UPDATE reports SET status = ?, history = ? WHERE id = ?", (new_status, updated_history, report_id))
#     conn.commit()
#     conn.close()

# def load_all_reports():
#     conn = sqlite3.connect(DB_NAME)
#     df = pd.read_sql_query("SELECT * FROM reports", conn)
#     conn.close()
#     return df

# def load_access_logs():
#     conn = sqlite3.connect(DB_NAME)
#     df = pd.read_sql_query("SELECT * FROM access_logs ORDER BY id DESC", conn)
#     conn.close()
#     return df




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
    
    # בדיקה ווידוא שהעמודה department קיימת בטבלאות קיימות (Migration במידת הצורך)
    try:
        c.execute("ALTER TABLE reports ADD COLUMN department TEXT DEFAULT 'כללי'")
        conn.commit()
    except sqlite3.OperationalError:
        pass # העמודה כבר קיימת

    c.execute('''CREATE TABLE IF NOT EXISTS access_logs 
                  (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                   login_time TEXT, access_status TEXT, details TEXT)''')
    conn.commit()
    conn.close()

def save_to_db(entry):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    initial_history = f"[{entry['תאריך']}] פנייה נוצרה. סטטוס: חדש."
    c.execute("""INSERT INTO reports 
                  (date, name, personal_id, category, urgency, confidence, summary, action_item, original_text, sentiment, history, file_path, department) 
                  VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
              (entry['תאריך'], entry['שם'], entry['מספר אישי'], entry['קטגוריה'], 
               entry['דחיפות'], entry['רמת דיוק'], entry['תקציר'], entry['המלצה'], 
               entry['טקסט_מקור'], entry['sentiment'], initial_history, entry.get('file_path', ''), entry.get('department', 'כללי')))
    conn.commit()
    conn.close()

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