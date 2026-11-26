import hashlib
import streamlit as st
import pandas as pd
import os
import html
import json
from datetime import date, datetime
import time
import plotly.io as pio
import database as db
import ai_engine as ai
import utils
import style_utils 
import charts_utils 
import pdf_utils 
from dotenv import load_dotenv

load_dotenv()

ADMIN_CODE = os.getenv("ADMIN_CODE", "NONE_SET")
ADMIN_MAX_FAILED_ATTEMPTS = 3
ADMIN_COOLDOWN_SECONDS = 60

# הגדרות דף
st.set_page_config(
    page_title="TeamCare AI", 
    page_icon="https://img.icons8.com/fluency/48/group.png", 
    layout="wide"
)

# אתחול בסיס הנתונים
db.init_db()

# הפעלת עיצוב מותאם אישית וכותרת עליונה מעוצבת
style_utils.apply_custom_style()
style_utils.display_header()

# תפריט ניווט צדי
with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/group.png", width=60)
    st.title("TeamCare AI")
    st.caption("מערכת ניהול רווחה וקבלת החלטות ארגונית")
    mode = st.radio("בחר פעולה:", ["📝 דיווח / משוב עובד", "🔐 כניסת מנהל / HR"])
    
    access_granted = False
    if "מנהל" in mode:
        locked_until = st.session_state.get("admin_login_locked_until", 0)
        cooldown_remaining = locked_until - time.monotonic()
        if cooldown_remaining > 0:
            st.session_state["logged_in"] = False
            st.error(
                "הגישה ננעלה זמנית לאחר ניסיונות שגויים. "
                f"ניתן לנסות שוב בעוד {int(cooldown_remaining + 0.999)} שניות."
            )
            st.button("בדוק שוב אם הנעילה הסתיימה")
        else:
            if locked_until:
                st.session_state.pop("admin_login_locked_until", None)
                st.session_state["admin_failed_attempts"] = 0
            with st.form("admin_login_form", clear_on_submit=True):
                admin_code = st.text_input("קוד גישה", type="password")
                login_submitted = st.form_submit_button("כניסת מנהל")

            if login_submitted:
                if admin_code == ADMIN_CODE:
                    if not st.session_state.get("logged_in", False):
                        utils.log_access("כניסה מוצלחת")
                    st.session_state["logged_in"] = True
                    st.session_state["admin_failed_attempts"] = 0
                    st.session_state.pop("admin_login_locked_until", None)
                else:
                    utils.log_access("ניסיון כשל", "הוזן קוד שגוי")
                    st.session_state["logged_in"] = False
                    failed_attempts = (
                        st.session_state.get("admin_failed_attempts", 0) + 1
                    )
                    st.session_state["admin_failed_attempts"] = failed_attempts
                    if failed_attempts >= ADMIN_MAX_FAILED_ATTEMPTS:
                        st.session_state["admin_login_locked_until"] = (
                            time.monotonic() + ADMIN_COOLDOWN_SECONDS
                        )
                        st.session_state["admin_failed_attempts"] = 0
                        st.error(
                            "הגישה ננעלה זמנית לאחר 3 ניסיונות שגויים. "
                            f"ניתן לנסות שוב בעוד {ADMIN_COOLDOWN_SECONDS} שניות."
                        )
                    else:
                        st.error(
                            f"קוד שגוי. נותרו "
                            f"{ADMIN_MAX_FAILED_ATTEMPTS - failed_attempts} ניסיונות "
                            "לפני נעילה זמנית."
                        )
            elif st.session_state.get("logged_in", False):
                st.success("גישה מאושרת")

            access_granted = st.session_state.get("logged_in", False)

# --- ממשק דיווח עובד ---
if mode == "📝 דיווח / משוב עובד":
    st.session_state['logged_in'] = False 
    st.header("מרכז פניות ומשוב עובדים")
    
    with st.form("report_form", clear_on_submit=True):
        col1, col2, col3 = st.columns(3)
        name = col1.text_input("שם מלא", placeholder="ישראל ישראלי")
        personal_id = col2.text_input("מספר עובד", placeholder="למשל: 12345", help="5-8 ספרות")
        department = col3.selectbox("מחלקה בארגון", ["פיתוח (R&D)", "משאבי אנוש (HR)", "שיווק ומכירות", "שירות לקוחות", "תפעול ולוגיסטיקה", "הנהלה", "אחר"])
        
        report_text = st.text_area("תאר/י את הפנייה או המשוב (פיננסי, קריירה, משפחתי, רפואי וכו')", 
                                  placeholder="פרט/י כאן את מהות הבקשה או הנושא כדי שנוכל לסייע בצורה המיטבית...",
                                  height=150)
        
        uploaded_file = st.file_uploader("צרף מסמכים או קבצים רלוונטיים (אופציונלי)", type=['pdf', 'png', 'jpg', 'jpeg'])
        
        submit = st.form_submit_button("שלח פנייה למנהל / HR")
        
        if submit:
            if not name or not personal_id or not report_text:
                st.error("⚠️ נא למלא את כל שדות החובה (שם, מספר עובד ותיאור הפנייה).")
            
            elif not utils.is_valid_employee_id(personal_id):
                st.error("❌ מספר עובד לא תקין. יש להזין 5 עד 8 ספרות.")
            
            elif len(report_text) < 15:
                st.warning("📝 תיאור הפנייה קצר מדי. אנא פרט/י מעט יותר עבור ניתוח ה-AI.")
            
            else:
                with st.spinner("ה-AI מנתח את הפנייה..."):
                    try:
                        saved_path = utils.save_uploaded_file(uploaded_file)
                        res = ai.analyze_report(report_text)
                        
                        if res:
                            cat_map = {"Financial": "פיננסי", "Career": "קריירה", "Family": "משפחתי", "Mental": "נפשי/רווחה", "Logistics": "לוגיסטי", "Medical": "רפואי"}
                            entry = {
                                "תאריך": datetime.now().strftime("%d/%m/%Y %H:%M"),
                                "שם": name.strip(), 
                                "מספר אישי": personal_id.strip(),
                                "מחלקה": department,
                                "קטגוריה": cat_map.get(res['category'], res['category']),
                                "דחיפות": res['urgency'], 
                                "רמת דיוק": res['confidence'],
                                "תקציר": res['summary'], 
                                "המלצה": res['action_item'],
                                "טקסט_מקור": report_text, 
                                "sentiment": res.get('sentiment', 3),
                                "file_path": saved_path 
                            }
                            db.save_to_db(entry)
                            st.success("✅ הפנייה נשמרה במערכת ותועבר לטיפול צוות ה-HR.")

                            if entry['דחיפות'] >= 8:
                                alert_text = (
                                    f"🚨 <b>פנייה דחופה התקבלה!</b>\n\n"
                                    f"🏢 <b>מחלקה:</b> {html.escape(entry['מחלקה'])}\n"
                                    f"📂 <b>קטגוריה:</b> {html.escape(entry['קטגוריה'])}\n"
                                    f"⚠️ <b>רמת דחיפות:</b> {entry['דחיפות']}/10\n"
                                )
                                if not utils.send_telegram_alert(alert_text):
                                    st.warning(
                                        "הפנייה נשמרה, אך התראת Telegram לא נשלחה."
                                    )
                        else:
                            st.error("⚠️ לא ניתן היה לנתח את הפנייה. ייתכן שחלה חריגת מכסה (Rate Limit) או שהתקבל מבנה פלט שגוי מה-AI לאחר מספר נסיונות, אנא נסה שנית בעוד דקה.")
                    except Exception as e:
                        st.error(f"שגיאה בעיבוד הנתונים: {e}")

# --- ממשק מנהל / HR ---
elif mode == "🔐 כניסת מנהל / HR":
    if access_granted:
        # הגדרה מחדש של כל 6 הלשוניות בצורה מסודרת הכוללת את tab_logs
        tab_main, tab_charts, tab_pdf, tab_rag, tab_logs, tab_ask = st.tabs([
            "📊 לוח בקרה", 
            "📈 ניתוח ויזואלי", 
            "📄 דוח מנהלים PDF",
            "📚 ניהול נהלים (RAG)",
            "📜 לוגי כניסה ופעולות", 
            "💬 שאל את הנתונים"
        ])
        
        df_raw = db.load_all_reports()
        df_policies = db.load_all_policies()
        df_action_plans = db.load_all_action_plans()

        with tab_main:
            st.header("📊 לוח ניהול רווחה ומשאבי אנוש")
            if not df_raw.empty:
                # עדכון הרף ל-8 ומעלה בהתאם להתראות הטלגרם
                critical_reports = df_raw[(df_raw['urgency'] >= 8) & (df_raw['status'] == 'חדש')]
                if not critical_reports.empty:
                    st.subheader("🚨 פניות דחופות לטיפול מיידי")
                    for _, row in critical_reports.iterrows():
                        with st.container(border=True):
                            c1, c2 = st.columns([1, 4])
                            with c1:
                                st.error(f"ID: {row['id']}")
                                st.write(f"⚠️ דחיפות: **{row['urgency']}/10**")
                            with c2:
                                dept_display = f" | 🏢 מחלקה: {row['department']}" if 'department' in row and row['department'] else ""
                                st.write(f"👤 **עובד:** {row['name']} ({row['personal_id']}){dept_display}")
                                st.write(f"📝 **תקציר:** {row['summary']}")
                                if row['file_path']:
                                    attachment = utils.read_attachment(row['file_path'])
                                    if attachment is not None:
                                        st.download_button(
                                            f"📥 הורד קובץ מצורף פנייה {row['id']}",
                                            attachment,
                                            file_name=os.path.basename(row['file_path']),
                                        )
                                    else:
                                        st.warning(
                                            f"הקובץ המצורף לפנייה {row['id']} "
                                            "אינו זמין בדיסק."
                                        )

                st.divider()
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("סה-כ פניות", len(df_raw))
                m2.metric("בטיפול", len(df_raw[df_raw['status'] == 'בטיפול']))
                m3.metric("דחיפות ממוצעת", f"{round(df_raw['urgency'].mean(), 1)}/10")
                m4.metric("מדד שביעות רצון (1-5)", f"{round(df_raw['sentiment'].mean(), 1)}")

                st.divider()
                st.subheader("⚙️ ניהול ועדכון פנייה (ציר זמן)")
                col_id, col_stat, col_note = st.columns([1, 1, 3])
                with col_id:
                    selected_id = st.selectbox("בחר מזהה (ID):", df_raw['id'].sort_values(ascending=False), key="update_id")
                
                current_row = df_raw[df_raw['id'] == selected_id].iloc[0]
                with col_stat:
                    new_s = st.selectbox("סטטוס חדש:", ["חדש", "בטיפול", "סגור"], 
                                         index=["חדש", "בטיפול", "סגור"].index(current_row['status']))
                with col_note:
                    note = st.text_input("הוסף הערה לתיעוד (למשל: 'שוחחתי עם העובד והופנה לייעוץ'):")
                
                if st.button("בצע עדכון ותיעוד"):
                    if note:
                        db.update_status_with_note(selected_id, new_s, note)
                        utils.log_access("עדכון פנייה", f"פנייה {selected_id} עודכנה ל-{new_s}")
                        st.success(f"פנייה {selected_id} עודכנה בהצלחה!")
                        st.rerun()
                    else:
                        st.warning("אנא כתוב הערה כדי לתעד את הפעולה בציר הזמן.")

                if current_row['file_path']:
                    attachment = utils.read_attachment(current_row['file_path'])
                    if attachment is not None:
                        st.info(f"📎 פנייה זו כוללת קובץ מצורף.")
                        st.download_button(
                            "📥 לחץ כאן להורדת הקובץ",
                            attachment,
                            file_name=os.path.basename(current_row['file_path']),
                        )
                    else:
                        st.warning("הקובץ המצורף אינו זמין בדיסק.")

                with st.expander(f"🕒 צפה בציר זמן (Audit Trail) עבור פנייה {selected_id}"):
                    st.text(current_row['history'] if current_row['history'] else "אין תיעוד זמין.")

                st.divider()
                with st.expander("🔍 כלי חיפוש וסינון פניות (כולל סינון מחלקות)"):
                    col_s, col_d, col_c, col_st = st.columns([2, 1, 1, 1])
                    search_query = col_s.text_input("חיפוש חופשי (שם, מזהה, תוכן):")
                    
                    available_depts = ["הכל"] + sorted(df_raw['department'].unique().tolist()) if 'department' in df_raw.columns else ["הכל"]
                    sel_dept = col_d.selectbox("מחלקה:", available_depts)
                    
                    sel_cat = col_c.selectbox("קטגוריה:", ["הכל"] + sorted(df_raw['category'].unique().tolist()))
                    sel_stat = col_st.selectbox("סטטוס:", ["הכל"] + sorted(df_raw['status'].unique().tolist()))

                df = df_raw.copy()
                if search_query:
                    df = df[df.apply(lambda r: search_query.lower() in str(r['name']).lower() or search_query in str(r['personal_id']) or search_query.lower() in str(r['original_text']).lower(), axis=1)]
                if sel_dept != "הכל": 
                    df = df[df['department'] == sel_dept]
                if sel_cat != "הכל": 
                    df = df[df['category'] == sel_cat]
                if sel_stat != "הכל": 
                    df = df[df['status'] == sel_stat]

                st.subheader(f"📋 רשימת פניות ({len(df)})")
                display_df = df.drop(columns=['history', 'file_path'])
                styled_df = display_df.style.background_gradient(subset=['urgency'], cmap='OrRd', vmin=1, vmax=10)
                st.dataframe(styled_df, use_container_width=True)

                csv = df.to_csv(index=False).encode('utf-8-sig')
                st.download_button("📥 הורד דו-ח CSV מלא", csv, "teamcare_report.csv")
            else:
                st.info("אין פניות במערכת כרגע.")

            st.divider()
            st.subheader("✅ תוכניות פעולה למעקב")
            if "action_plan_status_message" in st.session_state:
                st.success(st.session_state.pop("action_plan_status_message"))
            if not df_action_plans.empty:
                active_count, overdue_count = utils.summarize_action_plans(
                    df_action_plans, today=date.today()
                )
                plan_metrics = st.columns(2)
                plan_metrics[0].metric("תוכניות פתוחות ובטיפול", active_count)
                plan_metrics[1].metric("תוכניות פעילות באיחור", overdue_count)
                if overdue_count:
                    st.warning(
                        f"יש {overdue_count} תוכניות פעילות שמועד היעד שלהן עבר."
                    )
                plan_status_filter = st.selectbox(
                    "סינון תוכניות לפי סטטוס",
                    ["הכל", "פתוחה", "בטיפול", "הושלמה"],
                    key="action_plan_status_filter",
                )
                displayed_plans = df_action_plans
                if plan_status_filter != "הכל":
                    displayed_plans = df_action_plans[
                        df_action_plans["status"] == plan_status_filter
                    ]
                st.dataframe(
                    displayed_plans, use_container_width=True, hide_index=True
                )
                st.markdown("**עדכון סטטוס תוכנית פעולה**")
                plan_ids = [int(plan_id) for plan_id in df_action_plans["id"]]
                plan_labels = {
                    int(row["id"]): (
                        f"{row['id']} — {row['department']}: {row['action_item']}"
                    )
                    for _, row in df_action_plans.iterrows()
                }
                with st.form("action_plan_status_form"):
                    selected_plan_id = st.selectbox(
                        "בחר תוכנית פעולה לפי מזהה",
                        options=plan_ids,
                        format_func=lambda plan_id: plan_labels[plan_id],
                    )
                    selected_plan = df_action_plans[
                        df_action_plans["id"] == selected_plan_id
                    ]
                    current_plan_status = (
                        str(selected_plan.iloc[0]["status"])
                        if not selected_plan.empty
                        else "פתוחה"
                    )
                    plan_statuses = ["פתוחה", "בטיפול", "הושלמה"]
                    selected_status = st.selectbox(
                        "סטטוס חדש",
                        options=plan_statuses,
                        index=(
                            plan_statuses.index(current_plan_status)
                            if current_plan_status in plan_statuses
                            else 0
                        ),
                    )
                    update_plan_status = st.form_submit_button("עדכן סטטוס")
                    if update_plan_status:
                        if db.update_action_plan_status(
                            selected_plan_id, selected_status
                        ):
                            utils.log_access(
                                "עדכון סטטוס תוכנית פעולה",
                                f"תוכנית {selected_plan_id} עודכנה ל-{selected_status}",
                            )
                            st.session_state["action_plan_status_message"] = (
                                f"סטטוס תוכנית {selected_plan_id} עודכן ל-"
                                f"{selected_status}."
                            )
                            st.rerun()
                        else:
                            st.error(
                                "לא ניתן לעדכן את הסטטוס: תוכנית הפעולה לא נמצאה."
                            )
            else:
                st.info("עדיין לא תועדו תוכניות פעולה.")
        
        with tab_charts:
            charts_utils.display_visual_analysis(df_raw)

        with tab_pdf:
            st.header("📄 מחולל דוחות מנהלים (PDF)")
            st.write("הפק דוח סיכום ארגוני מקצועי הכולל מדדים מרכזיים ופניות אחרונות מוכן להנהלה.")
            if not df_raw.empty:
                if st.button("הפק דוח PDF עכשיו"):
                    pdf_path = pdf_utils.generate_pdf_summary(df_raw)
                    with open(pdf_path, "rb") as f:
                        st.download_button(
                            "📥 הורד את הדוח המוכן (PDF)", 
                            f, 
                            file_name="TeamCare_Executive_Report.pdf", 
                            mime="application/pdf"
                        )
            else:
                st.warning("אין נתונים להפקת דוח.")

        with tab_rag:
            st.header("📚 העלאה וניהול נהלי חברה (בסיס ידע RAG)")
            st.write("העלה לכאן מסמכי מדיניות ארגונית, ספרי עובד או נוהלי רווחה כדי שה-AI ישתמש בהם במענה לשאלות מנהלים.")
            if "policy_management_message" in st.session_state:
                st.success(st.session_state.pop("policy_management_message"))
            
            with st.form("policy_upload_form", clear_on_submit=True):
                policy_title = st.text_input("כותרת המסמך או הנוהל (למשל: 'נוהל חופשות והיעדרויות 2026')")
                policy_text_content = st.text_area("תוכן הנוהל המלא / סעיפים מרכזיים:", height=200, placeholder="הדבק כאן את הטקסט מתוך מסמך המדיניות...")
                submit_policy = st.form_submit_button("שמור נוהל בבסיס הידע החכם")
                
                if submit_policy:
                    if policy_title and policy_text_content:
                        db.save_policy_to_db(policy_title, policy_text_content)
                        utils.log_access("הוספת נוהל", f"נוהל חדש: {policy_title}")
                        st.session_state["policy_management_message"] = (
                            f"✅ הנוהל '{policy_title}' נוסף בהצלחה לבסיס הידע של ה-RAG."
                        )
                        st.rerun()
                    else:
                        st.error("⚠️ נא למלא את כותרת המסמך ואת תוכנו.")
            
            st.divider()
            st.subheader("📋 נהלים ומסמכים קיימים במערכת")
            if not df_policies.empty:
                st.dataframe(
                    df_policies[
                        ['id', 'title', 'uploaded_date', 'updated_date']
                    ],
                    use_container_width=True,
                )
                policy_ids = [int(policy_id) for policy_id in df_policies["id"]]
                policy_titles = {
                    int(row["id"]): str(row["title"])
                    for _, row in df_policies.iterrows()
                }
                selected_policy_id = st.selectbox(
                    "בחר נוהל לעריכה או למחיקה",
                    options=policy_ids,
                    format_func=lambda policy_id: (
                        f"{policy_id} — {policy_titles[policy_id]}"
                    ),
                    key="managed_policy_id",
                )
                selected_policy_rows = df_policies[
                    df_policies["id"] == selected_policy_id
                ].reset_index(drop=True)
                if selected_policy_rows.empty:
                    st.warning(
                        "הנוהל שנבחר כבר אינו קיים. יש לבחור נוהל אחר מהרשימה."
                    )
                else:
                    selected_policy = selected_policy_rows.iloc[0]
                    with st.form(f"policy_edit_form_{selected_policy_id}"):
                        edited_title = st.text_input(
                            "כותרת הנוהל",
                            value=str(selected_policy["title"]),
                            key=f"policy_title_{selected_policy_id}",
                        )
                        edited_content = st.text_area(
                            "תוכן הנוהל",
                            value=str(selected_policy["content"]),
                            height=200,
                            key=f"policy_content_{selected_policy_id}",
                        )
                        submit_edit = st.form_submit_button("שמור שינויים בנוהל")
                        if submit_edit:
                            if edited_title.strip() and edited_content.strip():
                                if db.update_policy_in_db(
                                    selected_policy_id,
                                    edited_title.strip(),
                                    edited_content,
                                ):
                                    utils.log_access(
                                        "עריכת נוהל",
                                        f"נוהל {selected_policy_id}: "
                                        f"{edited_title.strip()}",
                                    )
                                    st.session_state["policy_management_message"] = (
                                        f"✅ הנוהל '{edited_title.strip()}' עודכן "
                                        "בהצלחה."
                                    )
                                    st.rerun()
                                else:
                                    st.error(
                                        "לא ניתן לעדכן את הנוהל: הוא לא נמצא במערכת."
                                    )
                            else:
                                st.error("⚠️ יש למלא כותרת ותוכן לנוהל.")

                    st.warning(
                        f"מחיקת הנוהל '{policy_titles[selected_policy_id]}' היא קבועה "
                        "ותסיר אותו גם מתוצאות החיפוש."
                    )
                    with st.form(f"policy_delete_form_{selected_policy_id}"):
                        confirm_delete = st.checkbox(
                            "אני מאשר/ת למחוק נוהל זה לצמיתות",
                            key=f"policy_delete_confirm_{selected_policy_id}",
                        )
                        submit_delete = st.form_submit_button("מחק נוהל")
                        if submit_delete:
                            if not confirm_delete:
                                st.error("יש לאשר את המחיקה לפני ביצועה.")
                            elif db.delete_policy_from_db(selected_policy_id):
                                utils.log_access(
                                    "מחיקת נוהל",
                                    f"נוהל {selected_policy_id}: "
                                    f"{policy_titles[selected_policy_id]}",
                                )
                                st.session_state["policy_management_message"] = (
                                    f"🗑️ הנוהל '{policy_titles[selected_policy_id]}' "
                                    "נמחק בהצלחה."
                                )
                                st.rerun()
                            else:
                                st.error(
                                    "לא ניתן למחוק את הנוהל: הוא לא נמצא במערכת."
                                )
            else:
                st.info("עדיין לא הועלו נהלים למערכת.")

        with tab_logs:
            st.subheader("📜 היסטוריית כניסות ופעולות")
            logs_df = db.load_access_logs()
            if not logs_df.empty:
                st.dataframe(logs_df, use_container_width=True)
            else:
                st.info("אין לוגים זמינים במערכת כרגע.")

        with tab_ask:
            st.header("💬 צ'אט תובנות AI משולב Semantic RAG")
            st.write(
                "העוזר משלב נתונים ארגוניים, מדדים ומאגר נהלים, ומפעיל כלים "
                "בהדרגה כדי להשיב על שאלות מורכבות."
            )
            
            if "chat_history" not in st.session_state:
                st.session_state.chat_history = []
            if "agent_message_history" not in st.session_state:
                message_history = ai.create_chat_history()
                for message in st.session_state.chat_history:
                    if message["role"] == "user":
                        message_history.add_user_message(message["content"])
                    elif message["role"] == "assistant":
                        message_history.add_ai_message(message["content"])
                st.session_state.agent_message_history = message_history

            if st.button("🔄 התחל שיחה מחדש"):
                st.session_state.chat_history = []
                st.session_state.pop("generated_comparison_chart", None)
                st.session_state.agent_message_history = ai.create_chat_history()
                st.session_state.pop("chat_audio_input", None)
                st.session_state.pop("processed_chat_audio_digest", None)
                st.session_state.pop("chat_prompt", None)
                st.session_state.pop("chat_audio_notice", None)
                st.rerun()

            last_assistant_index = next(
                (
                    index
                    for index in range(len(st.session_state.chat_history) - 1, -1, -1)
                    if st.session_state.chat_history[index]["role"] == "assistant"
                ),
                None,
            )
            for message_index, message in enumerate(st.session_state.chat_history):
                with st.chat_message(message["role"]):
                    st.markdown(message["content"])
                    chart = message.get("chart")
                    if (
                        message_index == last_assistant_index
                        and chart is None
                    ):
                        chart = st.session_state.get("generated_comparison_chart")
                    if (
                        message_index == last_assistant_index
                        and chart is not None
                    ):
                        st.plotly_chart(
                            chart,
                            use_container_width=True,
                            key=f"chat-chart-{message_index}",
                        )

            audio_file = st.audio_input(
                "הקליטו שאלה בקול", key="chat_audio_input"
            )
            if audio_file is not None:
                audio_bytes = audio_file.getvalue()
                audio_digest = hashlib.sha256(audio_bytes).hexdigest()
                if audio_digest != st.session_state.get(
                    "processed_chat_audio_digest"
                ):
                    st.session_state["processed_chat_audio_digest"] = audio_digest
                    with st.spinner("מתמלל את השאלה..."):
                        transcript = ai.transcribe_audio(
                            audio_bytes, mime_type=audio_file.type or "audio/wav"
                        )
                    if transcript:
                        st.session_state["chat_prompt"] = transcript
                        st.session_state["chat_audio_notice"] = (
                            "success",
                            "התמלול מוכן. אפשר לערוך אותו ולשלוח את השאלה.",
                        )
                    else:
                        st.session_state["chat_audio_notice"] = (
                            "warning",
                            "לא הצלחנו להפיק תמלול מההקלטה. אפשר לנסות שוב או להקליד את השאלה.",
                        )

            audio_notice = st.session_state.pop("chat_audio_notice", None)
            if audio_notice:
                notice_type, notice_text = audio_notice
                if notice_type == "success":
                    st.success(notice_text)
                else:
                    st.warning(notice_text)

            with st.form(key="chat_form", clear_on_submit=True):
                prompt = st.text_input(
                    "שאלו על נתוני הארגון, הנהלים, מגמות או צעדים מומלצים...",
                    key="chat_prompt",
                )
                submit_chat = st.form_submit_button("שלח שאלה")

            if submit_chat and prompt:
                st.session_state.chat_history.append({"role": "user", "content": prompt})
                st.session_state.pop("generated_comparison_chart", None)
                previous_agent_message_count = len(
                    st.session_state.agent_message_history.messages
                )
                with st.status("העוזר בוחן את השאלה...", expanded=True) as agent_status:
                    try:
                        ai_response = ai.run_agent_turn(
                            prompt,
                            st.session_state.agent_message_history,
                            progress_callback=agent_status.write,
                        )
                        agent_status.update(
                            label="הניתוח הושלם",
                            state="complete",
                            expanded=False,
                        )
                    except Exception as error:
                        ai_response = f"שגיאה בהפעלת העוזר: {error}"
                        st.session_state.agent_message_history.add_ai_message(ai_response)
                        agent_status.update(
                            label="העוזר לא הצליח להשלים את הבקשה",
                            state="error",
                            expanded=True,
                        )
                
                assistant_message = {"role": "assistant", "content": ai_response}
                chart = st.session_state.get("generated_comparison_chart")
                if chart is None:
                    for tool_message in reversed(
                        st.session_state.agent_message_history.messages[
                            previous_agent_message_count:
                        ]
                    ):
                        if (
                            getattr(tool_message, "type", None) == "tool"
                            and getattr(tool_message, "name", None)
                            == "generate_comparison_chart"
                        ):
                            try:
                                tool_result = json.loads(tool_message.content)
                                figure_json = tool_result.get("figure_json")
                                if figure_json:
                                    chart = pio.from_json(figure_json)
                            except (json.JSONDecodeError, TypeError, ValueError) as error:
                                st.warning(f"לא ניתן להציג את הגרף שנוצר: {error}")
                            break
                if chart is not None:
                    assistant_message["chart"] = chart
                st.session_state.chat_history.append(assistant_message)
                utils.log_access("צ'אט AI משולב Semantic RAG", f"שאלה: {prompt}")
                st.rerun()
    else:
        st.warning("אנא הזן קוד גישה כדי לצפות במידע רגיש.")