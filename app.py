# import streamlit as st
# import pandas as pd
# import os
# from datetime import datetime
# import database as db
# import ai_engine as ai
# import utils
# import style_utils 
# import charts_utils 
# from dotenv import load_dotenv

# load_dotenv()

# ADMIN_CODE = os.getenv("ADMIN_CODE", "NONE_SET")

# # הגדרות דף
# st.set_page_config(
#     page_title="TeamCare AI", 
#     page_icon="https://img.icons8.com/fluency/48/group.png", 
#     layout="wide"
# )

# # אתחול בסיס הנתונים
# db.init_db()

# # הפעלת עיצוב מותאם אישית וכותרת עליונה מעוצבת
# style_utils.apply_custom_style()
# style_utils.display_header()

# # תפריט ניווט צדי
# with st.sidebar:
#     st.image("https://img.icons8.com/fluency/96/group.png", width=60)
#     st.title("TeamCare AI")
#     st.caption("מערכת ניהול רווחה וקבלת החלטות ארגונית")
#     mode = st.radio("בחר פעולה:", ["📝 דיווח / משוב עובד", "🔐 כניסת מנהל / HR"])
    
#     access_granted = False
#     if "מנהל" in mode:
#         admin_code = st.text_input("קוד גישה", type="password")
#         if admin_code == ADMIN_CODE: 
#             if not st.session_state.get('logged_in', False):
#                 utils.log_access("כניסה מוצלחת")
#                 st.session_state['logged_in'] = True
#             access_granted = True
#             st.success("גישה מאושרת")
#         elif admin_code != "":
#             utils.log_access("ניסיון כשל", "הוזן קוד שגוי")
#             st.error("קוד שגוי")

# # --- ממשק דיווח עובד ---
# if mode == "📝 דיווח / משוב עובד":
#     st.session_state['logged_in'] = False 
#     st.header("מרכז פניות ומשוב עובדים")
    
#     with st.form("report_form", clear_on_submit=True):
#         col1, col2 = st.columns(2)
#         name = col1.text_input("שם מלא", placeholder="ישראל ישראלי")
#         personal_id = col2.text_input("מספר עובד", placeholder="למשל: 12345", help="5-8 ספרות")
#         report_text = st.text_area("תאר/י את הפנייה או המשוב (פיננסי, קריירה, משפחתי, רפואי וכו')", 
#                                   placeholder="פרט/י כאן את מהות הבקשה או הנושא כדי שנוכל לסייע בצורה המיטבית...",
#                                   height=150)
        
#         uploaded_file = st.file_uploader("צרף מסמכים או קבצים רלוונטיים (אופציונלי)", type=['pdf', 'png', 'jpg', 'jpeg'])
        
#         submit = st.form_submit_button("שלח פנייה למנהל / HR")
        
#         if submit:
#             if not name or not personal_id or not report_text:
#                 st.error("⚠️ נא למלא את כל שדות החובה (שם, מספר עובד ותיאור הפנייה).")
            
#             elif not utils.is_valid_employee_id(personal_id):
#                 st.error("❌ מספר עובד לא תקין. יש להזין 5 עד 8 ספרות.")
            
#             elif len(report_text) < 15:
#                 st.warning("📝 תיאור הפנייה קצר מדי. אנא פרט/י מעט יותר עבור ניתוח ה-AI.")
            
#             else:
#                 with st.spinner("ה-AI מנתח את הפנייה..."):
#                     try:
#                         saved_path = utils.save_uploaded_file(uploaded_file)
#                         res = ai.analyze_report(report_text)
                        
#                         if res:
#                             cat_map = {"Financial": "פיננסי", "Career": "קריירה", "Family": "משפחתי", "Mental": "נפשי/רווחה", "Logistics": "לוגיסטי", "Medical": "רפואי"}
#                             entry = {
#                                 "תאריך": datetime.now().strftime("%d/%m/%Y %H:%M"),
#                                 "שם": name.strip(), 
#                                 "מספר אישי": personal_id.strip(),
#                                 "קטגוריה": cat_map.get(res['category'], res['category']),
#                                 "דחיפות": res['urgency'], 
#                                 "רמת דיוק": res['confidence'],
#                                 "תקציר": res['summary'], 
#                                 "המלצה": res['action_item'],
#                                 "טקסט_מקור": report_text, 
#                                 "sentiment": res.get('sentiment', 3),
#                                 "file_path": saved_path 
#                             }
#                             db.save_to_db(entry)
#                             st.success("✅ הפנייה נשמרה במערכת ותועבר לטיפול צוות ה-HR.")

#                             if entry['דחיפות'] >= 8:
#                                 alert_text = (
#                                     f"🚨 <b>פנייה דחופה התקבלה!</b>\n\n"
#                                     f"👤 <b>עובד:</b> {entry['שם']}\n"
#                                     f"🆔 <b>מספר עובד:</b> {entry['מספר אישי']}\n"
#                                     f"⚠️ <b>רמת דחיפות:</b> {entry['דחיפות']}/10\n"
#                                     f"📝 <b>תקציר:</b> {entry['תקציר']}"
#                                 )
#                                 utils.send_telegram_alert(alert_text)
#                         else:
#                             st.error("מכסת ה-AI הסתיימה. נסה שנית בעוד דקה.")
#                     except Exception as e:
#                         st.error(f"שגיאה בעיבוד הנתונים: {e}")

# # --- ממשק מנהל / HR ---
# elif mode == "🔐 כניסת מנהל / HR":
#     if access_granted:
#         tab_main, tab_charts, tab_logs, tab_ask = st.tabs([
#             "📊 לוח בקרה", 
#             "📈 ניתוח ויזואלי", 
#             "📜 לוגי כניסה ופעולות", 
#             "💬 שאל את הנתונים"
#         ])
        
#         df_raw = db.load_all_reports()

#         with tab_main:
#             st.header("📊 לוח ניהול רווחה ומשאבי אנוש")
#             if not df_raw.empty:
#                 critical_reports = df_raw[(df_raw['urgency'] >= 9) & (df_raw['status'] == 'חדש')]
#                 if not critical_reports.empty:
#                     st.subheader("🚨 פניות דחופות לטיפול מיידי")
#                     for _, row in critical_reports.iterrows():
#                         with st.container(border=True):
#                             c1, c2 = st.columns([1, 4])
#                             with c1:
#                                 st.error(f"ID: {row['id']}")
#                                 st.write(f"⚠️ דחיפות: **{row['urgency']}/10**")
#                             with c2:
#                                 st.write(f"👤 **עובד:** {row['name']} ({row['personal_id']})")
#                                 st.write(f"📝 **תקציר:** {row['summary']}")
#                                 if row['file_path']:
#                                     with open(row['file_path'], "rb") as f:
#                                         st.download_button(f"📥 הורד קובץ מצורף פנייה {row['id']}", f, file_name=os.path.basename(row['file_path']))

#                 st.divider()
#                 m1, m2, m3, m4 = st.columns(4)
#                 m1.metric("סה-כ פניות", len(df_raw))
#                 m2.metric("בטיפול", len(df_raw[df_raw['status'] == 'בטיפול']))
#                 m3.metric("דחיפות ממוצעת", f"{round(df_raw['urgency'].mean(), 1)}/10")
#                 m4.metric("מדד שביעות רצון (1-5)", f"{round(df_raw['sentiment'].mean(), 1)}")

#                 st.divider()
#                 st.subheader("⚙️ ניהול ועדכון פנייה (ציר זמן)")
#                 col_id, col_stat, col_note = st.columns([1, 1, 3])
#                 with col_id:
#                     selected_id = st.selectbox("בחר מזהה (ID):", df_raw['id'].sort_values(ascending=False), key="update_id")
                
#                 current_row = df_raw[df_raw['id'] == selected_id].iloc[0]
#                 with col_stat:
#                     new_s = st.selectbox("סטטוס חדש:", ["חדש", "בטיפול", "סגור"], 
#                                          index=["חדש", "בטיפול", "סגור"].index(current_row['status']))
#                 with col_note:
#                     note = st.text_input("הוסף הערה לתיעוד (למשל: 'שוחחתי עם העובד והופנה לייעוץ'):")
                
#                 if st.button("בצע עדכון ותיעוד"):
#                     if note:
#                         db.update_status_with_note(selected_id, new_s, note)
#                         utils.log_access("עדכון פנייה", f"פנייה {selected_id} עודכנה ל-{new_s}")
#                         st.success(f"פנייה {selected_id} עודכנה בהצלחה!")
#                         st.rerun()
#                     else:
#                         st.warning("אנא כתוב הערה כדי לתעד את הפעולה בציר הזמן.")

#                 if current_row['file_path']:
#                     st.info(f"📎 פנייה זו כוללת קובץ מצורף.")
#                     with open(current_row['file_path'], "rb") as f:
#                         st.download_button("📥 לחץ כאן להורדת הקובץ", f, file_name=os.path.basename(current_row['file_path']))

#                 with st.expander(f"🕒 צפה בציר זמן (Audit Trail) עבור פנייה {selected_id}"):
#                     st.text(current_row['history'] if current_row['history'] else "אין תיעוד זמין.")

#                 st.divider()
#                 with st.expander("🔍 כלי חיפוש וסינון פניות"):
#                     col_s, col_c, col_st = st.columns([2, 1, 1])
#                     search_query = col_s.text_input("חיפוש חופשי (שם, מזהה, תוכן):")
#                     sel_cat = col_c.selectbox("קטגוריה:", ["הכל"] + sorted(df_raw['category'].unique().tolist()))
#                     sel_stat = col_st.selectbox("סטטוס:", ["הכל"] + sorted(df_raw['status'].unique().tolist()))

#                 df = df_raw.copy()
#                 if search_query:
#                     df = df[df.apply(lambda r: search_query.lower() in str(r['name']).lower() or search_query in str(r['personal_id']) or search_query.lower() in str(r['original_text']).lower(), axis=1)]
#                 if sel_cat != "הכל": df = df[df['category'] == sel_cat]
#                 if sel_stat != "הכל": df = df[df['status'] == sel_stat]

#                 st.subheader(f"📋 רשימת פניות ({len(df)})")
#                 display_df = df.drop(columns=['history', 'file_path'])
#                 styled_df = display_df.style.background_gradient(subset=['urgency'], cmap='OrRd', vmin=1, vmax=10)
#                 st.dataframe(styled_df, use_container_width=True)

#                 csv = df.to_csv(index=False).encode('utf-8-sig')
#                 st.download_button("📥 הורד דו-ח CSV מלא", csv, "teamcare_report.csv")
#             else:
#                 st.info("אין פניות במערכת כרגע.")
        
#         with tab_charts:
#             charts_utils.display_visual_analysis(df_raw)

#         with tab_logs:
#             st.subheader("📜 היסטוריית כניסות ופעולות")
#             logs_df = db.load_access_logs()
#             if not logs_df.empty:
#                 st.dataframe(logs_df, use_container_width=True)

#         with tab_ask:
#             st.header("💬 תובנות AI על נתוני הארגון")
#             st.write("שאל שאלות חופשיות על הפניות (למשל: 'מה הנושא הכי נפוץ בקרב העובדים השבוע?').")
            
#             user_q = st.text_input("הכנס שאלה למערכת:")
#             if st.button("שאל את ה-AI"):
#                 if user_q and not df_raw.empty:
#                     with st.spinner("מנתח את הנתונים..."):
#                         answer = ai.answer_manager_question(user_q, df_raw)
#                         st.info(answer)
#                         utils.log_access("שאילתת AI", f"שאלה: {user_q}")
#                 elif df_raw.empty:
#                     st.warning("אין נתונים זמינים לניתוח.")
#                 else:
#                     st.warning("אנא הזן שאלה.")
#     else:
#         st.warning("אנא הזן קוד גישה כדי לצפות במידע רגיש.")




# import streamlit as st
# import pandas as pd
# import os
# from datetime import datetime
# import database as db
# import ai_engine as ai
# import utils
# import style_utils 
# import charts_utils 
# import pdf_utils  # הוספת קובץ העזר ליצירת דוחות PDF
# from dotenv import load_dotenv

# load_dotenv()

# ADMIN_CODE = os.getenv("ADMIN_CODE", "NONE_SET")

# # הגדרות דף
# st.set_page_config(
#     page_title="TeamCare AI", 
#     page_icon="https://img.icons8.com/fluency/48/group.png", 
#     layout="wide"
# )

# # אתחול בסיס הנתונים
# db.init_db()

# # הפעלת עיצוב מותאם אישית וכותרת עליונה מעוצבת
# style_utils.apply_custom_style()
# style_utils.display_header()

# # תפריט ניווט צדי
# with st.sidebar:
#     st.image("https://img.icons8.com/fluency/96/group.png", width=60)
#     st.title("TeamCare AI")
#     st.caption("מערכת ניהול רווחה וקבלת החלטות ארגונית")
#     mode = st.radio("בחר פעולה:", ["📝 דיווח / משוב עובד", "🔐 כניסת מנהל / HR"])
    
#     access_granted = False
#     if "מנהל" in mode:
#         admin_code = st.text_input("קוד גישה", type="password")
#         if admin_code == ADMIN_CODE: 
#             if not st.session_state.get('logged_in', False):
#                 utils.log_access("כניסה מוצלחת")
#                 st.session_state['logged_in'] = True
#             access_granted = True
#             st.success("גישה מאושרת")
#         elif admin_code != "":
#             utils.log_access("ניסיון כשל", "הוזן קוד שגוי")
#             st.error("קוד שגוי")

# # --- ממשק דיווח עובד ---
# if mode == "📝 דיווח / משוב עובד":
#     st.session_state['logged_in'] = False 
#     st.header("מרכז פניות ומשוב עובדים")
    
#     with st.form("report_form", clear_on_submit=True):
#         col1, col2 = st.columns(2)
#         name = col1.text_input("שם מלא", placeholder="ישראל ישראלי")
#         personal_id = col2.text_input("מספר עובד", placeholder="למשל: 12345", help="5-8 ספרות")
#         report_text = st.text_area("תאר/י את הפנייה או המשוב (פיננסי, קריירה, משפחתי, רפואי וכו')", 
#                                   placeholder="פרט/י כאן את מהות הבקשה או הנושא כדי שנוכל לסייע בצורה המיטבית...",
#                                   height=150)
        
#         uploaded_file = st.file_uploader("צרף מסמכים או קבצים רלוונטיים (אופציונלי)", type=['pdf', 'png', 'jpg', 'jpeg'])
        
#         submit = st.form_submit_button("שלח פנייה למנהל / HR")
        
#         if submit:
#             if not name or not personal_id or not report_text:
#                 st.error("⚠️ נא למלא את כל שדות החובה (שם, מספר עובד ותיאור הפנייה).")
            
#             elif not utils.is_valid_employee_id(personal_id):
#                 st.error("❌ מספר עובד לא תקין. יש להזין 5 עד 8 ספרות.")
            
#             elif len(report_text) < 15:
#                 st.warning("📝 תיאור הפנייה קצר מדי. אנא פרט/י מעט יותר עבור ניתוח ה-AI.")
            
#             else:
#                 with st.spinner("ה-AI מנתח את הפנייה..."):
#                     try:
#                         saved_path = utils.save_uploaded_file(uploaded_file)
#                         res = ai.analyze_report(report_text)
                        
#                         if res:
#                             cat_map = {"Financial": "פיננסי", "Career": "קריירה", "Family": "משפחתי", "Mental": "נפשי/רווחה", "Logistics": "לוגיסטי", "Medical": "רפואי"}
#                             entry = {
#                                 "תאריך": datetime.now().strftime("%d/%m/%Y %H:%M"),
#                                 "שם": name.strip(), 
#                                 "מספר אישי": personal_id.strip(),
#                                 "קטגוריה": cat_map.get(res['category'], res['category']),
#                                 "דחיפות": res['urgency'], 
#                                 "רמת דיוק": res['confidence'],
#                                 "תקציר": res['summary'], 
#                                 "המלצה": res['action_item'],
#                                 "טקסט_מקור": report_text, 
#                                 "sentiment": res.get('sentiment', 3),
#                                 "file_path": saved_path 
#                             }
#                             db.save_to_db(entry)
#                             st.success("✅ הפנייה נשמרה במערכת ותועבר לטיפול צוות ה-HR.")

#                             if entry['דחיפות'] >= 8:
#                                 alert_text = (
#                                     f"🚨 <b>פנייה דחופה התקבלה!</b>\n\n"
#                                     f"👤 <b>עובד:</b> {entry['שם']}\n"
#                                     f"🆔 <b>מספר עובד:</b> {entry['מספר אישי']}\n"
#                                     f"⚠️ <b>רמת דחיפות:</b> {entry['דחיפות']}/10\n"
#                                     f"📝 <b>תקציר:</b> {entry['תקציר']}"
#                                 )
#                                 utils.send_telegram_alert(alert_text)
#                         else:
#                             st.error("מכסת ה-AI הסתיימה. נסה שנית בעוד דקה.")
#                     except Exception as e:
#                         st.error(f"שגיאה בעיבוד הנתונים: {e}")

# # --- ממשק מנהל / HR ---
# elif mode == "🔐 כניסת מנהל / HR":
#     if access_granted:
#         # הוספת לשונית ה-PDF לטאבים הקיימים
#         tab_main, tab_charts, tab_pdf, tab_logs, tab_ask = st.tabs([
#             "📊 לוח בקרה", 
#             "📈 ניתוח ויזואלי", 
#             "📄 דוח מנהלים PDF",
#             "📜 לוגי כניסה ופעולות", 
#             "💬 שאל את הנתונים"
#         ])
        
#         df_raw = db.load_all_reports()

#         with tab_main:
#             st.header("📊 לוח ניהול רווחה ומשאבי אנוש")
#             if not df_raw.empty:
#                 critical_reports = df_raw[(df_raw['urgency'] >= 9) & (df_raw['status'] == 'חדש')]
#                 if not critical_reports.empty:
#                     st.subheader("🚨 פניות דחופות לטיפול מיידי")
#                     for _, row in critical_reports.iterrows():
#                         with st.container(border=True):
#                             c1, c2 = st.columns([1, 4])
#                             with c1:
#                                 st.error(f"ID: {row['id']}")
#                                 st.write(f"⚠️ דחיפות: **{row['urgency']}/10**")
#                             with c2:
#                                 st.write(f"👤 **עובד:** {row['name']} ({row['personal_id']})")
#                                 st.write(f"📝 **תקציר:** {row['summary']}")
#                                 if row['file_path']:
#                                     with open(row['file_path'], "rb") as f:
#                                         st.download_button(f"📥 הורד קובץ מצורף פנייה {row['id']}", f, file_name=os.path.basename(row['file_path']))

#                 st.divider()
#                 m1, m2, m3, m4 = st.columns(4)
#                 m1.metric("סה-כ פניות", len(df_raw))
#                 m2.metric("בטיפול", len(df_raw[df_raw['status'] == 'בטיפול']))
#                 m3.metric("דחיפות ממוצעת", f"{round(df_raw['urgency'].mean(), 1)}/10")
#                 m4.metric("מדד שביעות רצון (1-5)", f"{round(df_raw['sentiment'].mean(), 1)}")

#                 st.divider()
#                 st.subheader("⚙️ ניהול ועדכון פנייה (ציר זמן)")
#                 col_id, col_stat, col_note = st.columns([1, 1, 3])
#                 with col_id:
#                     selected_id = st.selectbox("בחר מזהה (ID):", df_raw['id'].sort_values(ascending=False), key="update_id")
                
#                 current_row = df_raw[df_raw['id'] == selected_id].iloc[0]
#                 with col_stat:
#                     new_s = st.selectbox("סטטוס חדש:", ["חדש", "בטיפול", "סגור"], 
#                                          index=["חדש", "בטיפול", "סגור"].index(current_row['status']))
#                 with col_note:
#                     note = st.text_input("הוסף הערה לתיעוד (למשל: 'שוחחתי עם העובד והופנה לייעוץ'):")
                
#                 if st.button("בצע עדכון ותיעוד"):
#                     if note:
#                         db.update_status_with_note(selected_id, new_s, note)
#                         utils.log_access("עדכון פנייה", f"פנייה {selected_id} עודכנה ל-{new_s}")
#                         st.success(f"פנייה {selected_id} עודכנה בהצלחה!")
#                         st.rerun()
#                     else:
#                         st.warning("אנא כתוב הערה כדי לתעד את הפעולה בציר הזמן.")

#                 if current_row['file_path']:
#                     st.info(f"📎 פנייה זו כוללת קובץ מצורף.")
#                     with open(current_row['file_path'], "rb") as f:
#                         st.download_button("📥 לחץ כאן להורדת הקובץ", f, file_name=os.path.basename(current_row['file_path']))

#                 with st.expander(f"🕒 צפה בציר זמן (Audit Trail) עבור פנייה {selected_id}"):
#                     st.text(current_row['history'] if current_row['history'] else "אין תיעוד זמין.")

#                 st.divider()
#                 with st.expander("🔍 כלי חיפוש וסינון פניות"):
#                     col_s, col_c, col_st = st.columns([2, 1, 1])
#                     search_query = col_s.text_input("חיפוש חופשי (שם, מזהה, תוכן):")
#                     sel_cat = col_c.selectbox("קטגוריה:", ["הכל"] + sorted(df_raw['category'].unique().tolist()))
#                     sel_stat = col_st.selectbox("סטטוס:", ["הכל"] + sorted(df_raw['status'].unique().tolist()))

#                 df = df_raw.copy()
#                 if search_query:
#                     df = df[df.apply(lambda r: search_query.lower() in str(r['name']).lower() or search_query in str(r['personal_id']) or search_query.lower() in str(r['original_text']).lower(), axis=1)]
#                 if sel_cat != "הכל": df = df[df['category'] == sel_cat]
#                 if sel_stat != "הכל": df = df[df['status'] == sel_stat]

#                 st.subheader(f"📋 רשימת פניות ({len(df)})")
#                 display_df = df.drop(columns=['history', 'file_path'])
#                 styled_df = display_df.style.background_gradient(subset=['urgency'], cmap='OrRd', vmin=1, vmax=10)
#                 st.dataframe(styled_df, use_container_width=True)

#                 csv = df.to_csv(index=False).encode('utf-8-sig')
#                 st.download_button("📥 הורד דו-ח CSV מלא", csv, "teamcare_report.csv")
#             else:
#                 st.info("אין פניות במערכת כרגע.")
        
#         with tab_charts:
#             charts_utils.display_visual_analysis(df_raw)

#         with tab_pdf:
#             st.header("📄 מחולל דוחות מנהלים (PDF)")
#             st.write("הפק דוח סיכום ארגוני מקצועי הכולל מדדים מרכזיים ופניות אחרונות מוכן להנהלה.")
#             if not df_raw.empty:
#                 if st.button("הפק דוח PDF עכשיו"):
#                     pdf_path = pdf_utils.generate_pdf_summary(df_raw)
#                     with open(pdf_path, "rb") as f:
#                         st.download_button(
#                             "📥 הורד את הדוח המוכן (PDF)", 
#                             f, 
#                             file_name="TeamCare_Executive_Report.pdf", 
#                             mime="application/pdf"
#                         )
#             else:
#                 st.warning("אין נתונים להפקת דוח.")

#         with tab_logs:
#             st.subheader("📜 היסטוריית כניסות ופעולות")
#             logs_df = db.load_access_logs()
#             if not logs_df.empty:
#                 st.dataframe(logs_df, use_container_width=True)

#         with tab_ask:
#             st.header("💬 תובנות AI על נתוני הארגון")
#             st.write("שאל שאלות חופשיות על הפניות (למשל: 'מה הנושא הכי נפוץ בקרב העובדים השבוע?').")
            
#             user_q = st.text_input("הכנס שאלה למערכת:")
#             if st.button("שאל את ה-AI"):
#                 if user_q and not df_raw.empty:
#                     with st.spinner("מנתח את הנתונים..."):
#                         answer = ai.answer_manager_question(user_q, df_raw)
#                         st.info(answer)
#                         utils.log_access("שאילתת AI", f"שאלה: {user_q}")
#                 elif df_raw.empty:
#                     st.warning("אין נתונים זמינים לניתוח.")
#                 else:
#                     st.warning("אנא הזן שאלה.")
#     else:
#         st.warning("אנא הזן קוד גישה כדי לצפות במידע רגיש.")







# import streamlit as st
# import pandas as pd
# import os
# from datetime import datetime
# import database as db
# import ai_engine as ai
# import utils
# import style_utils 
# import charts_utils 
# import pdf_utils 
# from dotenv import load_dotenv

# load_dotenv()

# ADMIN_CODE = os.getenv("ADMIN_CODE", "NONE_SET")

# # הגדרות דף
# st.set_page_config(
#     page_title="TeamCare AI", 
#     page_icon="https://img.icons8.com/fluency/48/group.png", 
#     layout="wide"
# )

# # אתחול בסיס הנתונים
# db.init_db()

# # הפעלת עיצוב מותאם אישית וכותרת עליונה מעוצבת
# style_utils.apply_custom_style()
# style_utils.display_header()

# # תפריט ניווט צדי
# with st.sidebar:
#     st.image("https://img.icons8.com/fluency/96/group.png", width=60)
#     st.title("TeamCare AI")
#     st.caption("מערכת ניהול רווחה וקבלת החלטות ארגונית")
#     mode = st.radio("בחר פעולה:", ["📝 דיווח / משוב עובד", "🔐 כניסת מנהל / HR"])
    
#     access_granted = False
#     if "מנהל" in mode:
#         admin_code = st.text_input("קוד גישה", type="password")
#         if admin_code == ADMIN_CODE: 
#             if not st.session_state.get('logged_in', False):
#                 utils.log_access("כניסה מוצלחת")
#                 st.session_state['logged_in'] = True
#             access_granted = True
#             st.success("גישה מאושרת")
#         elif admin_code != "":
#             utils.log_access("ניסיון כשל", "הוזן קוד שגוי")
#             st.error("קוד שגוי")

# # --- ממשק דיווח עובד ---
# if mode == "📝 דיווח / משוב עובד":
#     st.session_state['logged_in'] = False 
#     st.header("מרכז פניות ומשוב עובדים")
    
#     with st.form("report_form", clear_on_submit=True):
#         col1, col2, col3 = st.columns(3)
#         name = col1.text_input("שם מלא", placeholder="ישראל ישראלי")
#         personal_id = col2.text_input("מספר עובד", placeholder="למשל: 12345", help="5-8 ספרות")
#         department = col3.selectbox("מחלקה בארגון", ["פיתוח (R&D)", "משאבי אנוש (HR)", "שיווק ומכירות", "שירות לקוחות", "תפעול ולוגיסטיקה", "הנהלה", "אחר"])
        
#         report_text = st.text_area("תאר/י את הפנייה או המשוב (פיננסי, קריירה, משפחתי, רפואי וכו')", 
#                                   placeholder="פרט/י כאן את מהות הבקשה או הנושא כדי שנוכל לסייע בצורה המיטבית...",
#                                   height=150)
        
#         uploaded_file = st.file_uploader("צרף מסמכים או קבצים רלוונטיים (אופציונלי)", type=['pdf', 'png', 'jpg', 'jpeg'])
        
#         submit = st.form_submit_button("שלח פנייה למנהל / HR")
        
#         if submit:
#             if not name or not personal_id or not report_text:
#                 st.error("⚠️ נא למלא את כל שדות החובה (שם, מספר עובד ותיאור הפנייה).")
            
#             elif not utils.is_valid_employee_id(personal_id):
#                 st.error("❌ מספר עובד לא תקין. יש להזין 5 עד 8 ספרות.")
            
#             elif len(report_text) < 15:
#                 st.warning("📝 תיאור הפנייה קצר מדי. אנא פרט/י מעט יותר עבור ניתוח ה-AI.")
            
#             else:
#                 with st.spinner("ה-AI מנתח את הפנייה..."):
#                     try:
#                         saved_path = utils.save_uploaded_file(uploaded_file)
#                         res = ai.analyze_report(report_text)
                        
#                         if res:
#                             cat_map = {"Financial": "פיננסי", "Career": "קריירה", "Family": "משפחתי", "Mental": "נפשי/רווחה", "Logistics": "לוגיסטי", "Medical": "רפואי"}
#                             entry = {
#                                 "תאריך": datetime.now().strftime("%d/%m/%Y %H:%M"),
#                                 "שם": name.strip(), 
#                                 "מספר אישי": personal_id.strip(),
#                                 "מחלקה": department,
#                                 "קטגוריה": cat_map.get(res['category'], res['category']),
#                                 "דחיפות": res['urgency'], 
#                                 "רמת דיוק": res['confidence'],
#                                 "תקציר": res['summary'], 
#                                 "המלצה": res['action_item'],
#                                 "טקסט_מקור": report_text, 
#                                 "sentiment": res.get('sentiment', 3),
#                                 "file_path": saved_path 
#                             }
#                             db.save_to_db(entry)
#                             st.success("✅ הפנייה נשמרה במערכת ותועבר לטיפול צוות ה-HR.")

#                             if entry['דחיפות'] >= 8:
#                                 alert_text = (
#                                     f"🚨 <b>פנייה דחופה התקבלה!</b>\n\n"
#                                     f"👤 <b>עובד:</b> {entry['שם']} ({entry['מחלקה']})\n"
#                                     f"🆔 <b>מספר עובד:</b> {entry['מספר אישי']}\n"
#                                     f"⚠️ <b>רמת דחיפות:</b> {entry['דחיפות']}/10\n"
#                                     f"📝 <b>תקציר:</b> {entry['תקציר']}"
#                                 )
#                                 utils.send_telegram_alert(alert_text)
#                         else:
#                             st.error("מכסת ה-AI הסתיימה. נסה שנית בעוד דקה.")
#                     except Exception as e:
#                         st.error(f"שגיאה בעיבוד הנתונים: {e}")

# # --- ממשק מנהל / HR ---
# elif mode == "🔐 כניסת מנהל / HR":
#     if access_granted:
#         tab_main, tab_charts, tab_pdf, tab_logs, tab_ask = st.tabs([
#             "📊 לוח בקרה", 
#             "📈 ניתוח ויזואלי", 
#             "📄 דוח מנהלים PDF",
#             "📜 לוגי כניסה ופעולות", 
#             "💬 שאל את הנתונים"
#         ])
        
#         df_raw = db.load_all_reports()

#         with tab_main:
#             st.header("📊 לוח ניהול רווחה ומשאבי אנוש")
#             if not df_raw.empty:
#                 critical_reports = df_raw[(df_raw['urgency'] >= 9) & (df_raw['status'] == 'חדש')]
#                 if not critical_reports.empty:
#                     st.subheader("🚨 פניות דחופות לטיפול מיידי")
#                     for _, row in critical_reports.iterrows():
#                         with st.container(border=True):
#                             c1, c2 = st.columns([1, 4])
#                             with c1:
#                                 st.error(f"ID: {row['id']}")
#                                 st.write(f"⚠️ דחיפות: **{row['urgency']}/10**")
#                             with c2:
#                                 dept_display = f" | 🏢 מחלקה: {row['department']}" if 'department' in row and row['department'] else ""
#                                 st.write(f"👤 **עובד:** {row['name']} ({row['personal_id']}){dept_display}")
#                                 st.write(f"📝 **תקציר:** {row['summary']}")
#                                 if row['file_path']:
#                                     with open(row['file_path'], "rb") as f:
#                                         st.download_button(f"📥 הורד קובץ מצורף פנייה {row['id']}", f, file_name=os.path.basename(row['file_path']))

#                 st.divider()
#                 m1, m2, m3, m4 = st.columns(4)
#                 m1.metric("סה-כ פניות", len(df_raw))
#                 m2.metric("בטיפול", len(df_raw[df_raw['status'] == 'בטיפול']))
#                 m3.metric("דחיפות ממוצעת", f"{round(df_raw['urgency'].mean(), 1)}/10")
#                 m4.metric("מדד שביעות רצון (1-5)", f"{round(df_raw['sentiment'].mean(), 1)}")

#                 st.divider()
#                 st.subheader("⚙️ ניהול ועדכון פנייה (ציר זמן)")
#                 col_id, col_stat, col_note = st.columns([1, 1, 3])
#                 with col_id:
#                     selected_id = st.selectbox("בחר מזהה (ID):", df_raw['id'].sort_values(ascending=False), key="update_id")
                
#                 current_row = df_raw[df_raw['id'] == selected_id].iloc[0]
#                 with col_stat:
#                     new_s = st.selectbox("סטטוס חדש:", ["חדש", "בטיפול", "סגור"], 
#                                          index=["חדש", "בטיפול", "סגור"].index(current_row['status']))
#                 with col_note:
#                     note = st.text_input("הוסף הערה לתיעוד (למשל: 'שוחחתי עם העובד והופנה לייעוץ'):")
                
#                 if st.button("בצע עדכון ותיעוד"):
#                     if note:
#                         db.update_status_with_note(selected_id, new_s, note)
#                         utils.log_access("עדכון פנייה", f"פנייה {selected_id} עודכנה ל-{new_s}")
#                         st.success(f"פנייה {selected_id} עודכנה בהצלחה!")
#                         st.rerun()
#                     else:
#                         st.warning("אנא כתוב הערה כדי לתעד את הפעולה בציר הזמן.")

#                 if current_row['file_path']:
#                     st.info(f"📎 פנייה זו כוללת קובץ מצורף.")
#                     with open(current_row['file_path'], "rb") as f:
#                         st.download_button("📥 לחץ כאן להורדת הקובץ", f, file_name=os.path.basename(current_row['file_path']))

#                 with st.expander(f"🕒 צפה בציר זמן (Audit Trail) עבור פנייה {selected_id}"):
#                     st.text(current_row['history'] if current_row['history'] else "אין תיעוד זמין.")

#                 st.divider()
#                 with st.expander("🔍 כלי חיפוש וסינון פניות (כולל סינון מחלקות)"):
#                     col_s, col_d, col_c, col_st = st.columns([2, 1, 1, 1])
#                     search_query = col_s.text_input("חיפוש חופשי (שם, מזהה, תוכן):")
                    
#                     available_depts = ["הכל"] + sorted(df_raw['department'].unique().tolist()) if 'department' in df_raw.columns else ["הכל"]
#                     sel_dept = col_d.selectbox("מחלקה:", available_depts)
                    
#                     sel_cat = col_c.selectbox("קטגוריה:", ["הכל"] + sorted(df_raw['category'].unique().tolist()))
#                     sel_stat = col_st.selectbox("סטטוס:", ["הכל"] + sorted(df_raw['status'].unique().tolist()))

#                 df = df_raw.copy()
#                 if search_query:
#                     df = df[df.apply(lambda r: search_query.lower() in str(r['name']).lower() or search_query in str(r['personal_id']) or search_query.lower() in str(r['original_text']).lower(), axis=1)]
#                 if sel_dept != "הכל": 
#                     df = df[df['department'] == sel_dept]
#                 if sel_cat != "הכל": 
#                     df = df[df['category'] == sel_cat]
#                 if sel_stat != "הכל": 
#                     df = df[df['status'] == sel_stat]

#                 st.subheader(f"📋 רשימת פניות ({len(df)})")
#                 display_df = df.drop(columns=['history', 'file_path'])
#                 styled_df = display_df.style.background_gradient(subset=['urgency'], cmap='OrRd', vmin=1, vmax=10)
#                 st.dataframe(styled_df, use_container_width=True)

#                 csv = df.to_csv(index=False).encode('utf-8-sig')
#                 st.download_button("📥 הורד דו-ח CSV מלא", csv, "teamcare_report.csv")
#             else:
#                 st.info("אין פניות במערכת כרגע.")
        
#         with tab_charts:
#             charts_utils.display_visual_analysis(df_raw)

#         with tab_pdf:
#             st.header("📄 מחולל דוחות מנהלים (PDF)")
#             st.write("הפק דוח סיכום ארגוני מקצועי הכולל מדדים מרכזיים ופניות אחרונות מוכן להנהלה.")
#             if not df_raw.empty:
#                 if st.button("הפק דוח PDF עכשיו"):
#                     pdf_path = pdf_utils.generate_pdf_summary(df_raw)
#                     with open(pdf_path, "rb") as f:
#                         st.download_button(
#                             "📥 הורד את הדוח המוכן (PDF)", 
#                             f, 
#                             file_name="TeamCare_Executive_Report.pdf", 
#                             mime="application/pdf"
#                         )
#             else:
#                 st.warning("אין נתונים להפקת דוח.")

#         with tab_logs:
#             st.subheader("📜 היסטוריית כניסות ופעולות")
#             logs_df = db.load_access_logs()
#             if not logs_df.empty:
#                 st.dataframe(logs_df, use_container_width=True)

#         with tab_ask:
#             st.header("💬 תובנות AI על נתוני הארגון")
#             st.write("שאל שאלות חופשיות על הפניות (למשל: 'מה הנושא הכי נפוץ בקרב העובדים השבוע?').")
            
#             user_q = st.text_input("הכנס שאלה למערכת:")
#             if st.button("שאל את ה-AI"):
#                 if user_q and not df_raw.empty:
#                     with st.spinner("מנתח את הנתונים..."):
#                         answer = ai.answer_manager_question(user_q, df_raw)
#                         st.info(answer)
#                         utils.log_access("שאילתת AI", f"שאלה: {user_q}")
#                 elif df_raw.empty:
#                     st.warning("אין נתונים זמינים לניתוח.")
#                 else:
#                     st.warning("אנא הזן שאלה.")
#     else:
#         st.warning("אנא הזן קוד גישה כדי לצפות במידע רגיש.")


















# import streamlit as st
# import pandas as pd
# import os
# from datetime import datetime
# import database as db
# import ai_engine as ai
# import utils
# import style_utils 
# import charts_utils 
# import pdf_utils 
# from dotenv import load_dotenv

# load_dotenv()

# ADMIN_CODE = os.getenv("ADMIN_CODE", "NONE_SET")

# # הגדרות דף
# st.set_page_config(
#     page_title="TeamCare AI", 
#     page_icon="https://img.icons8.com/fluency/48/group.png", 
#     layout="wide"
# )

# # אתחול בסיס הנתונים
# db.init_db()

# # הפעלת עיצוב מותאם אישית וכותרת עליונה מעוצבת
# style_utils.apply_custom_style()
# style_utils.display_header()

# # תפריט ניווט צדי
# with st.sidebar:
#     st.image("https://img.icons8.com/fluency/96/group.png", width=60)
#     st.title("TeamCare AI")
#     st.caption("מערכת ניהול רווחה וקבלת החלטות ארגונית")
#     mode = st.radio("בחר פעולה:", ["📝 דיווח / משוב עובד", "🔐 כניסת מנהל / HR"])
    
#     access_granted = False
#     if "מנהל" in mode:
#         admin_code = st.text_input("קוד גישה", type="password")
#         if admin_code == ADMIN_CODE: 
#             if not st.session_state.get('logged_in', False):
#                 utils.log_access("כניסה מוצלחת")
#                 st.session_state['logged_in'] = True
#             access_granted = True
#             st.success("גישה מאושרת")
#         elif admin_code != "":
#             utils.log_access("ניסיון כשל", "הוזן קוד שגוי")
#             st.error("קוד שגוי")

# # --- ממשק דיווח עובד ---
# if mode == "📝 דיווח / משוב עובד":
#     st.session_state['logged_in'] = False 
#     st.header("מרכז פניות ומשוב עובדים")
    
#     with st.form("report_form", clear_on_submit=True):
#         col1, col2, col3 = st.columns(3)
#         name = col1.text_input("שם מלא", placeholder="ישראל ישראלי")
#         personal_id = col2.text_input("מספר עובד", placeholder="למשל: 12345", help="5-8 ספרות")
#         department = col3.selectbox("מחלקה בארגון", ["פיתוח (R&D)", "משאבי אנוש (HR)", "שיווק ומכירות", "שירות לקוחות", "תפעול ולוגיסטיקה", "הנהלה", "אחר"])
        
#         report_text = st.text_area("תאר/י את הפנייה או המשוב (פיננסי, קריירה, משפחתי, רפואי וכו')", 
#                                   placeholder="פרט/י כאן את מהות הבקשה או הנושא כדי שנוכל לסייע בצורה המיטבית...",
#                                   height=150)
        
#         uploaded_file = st.file_uploader("צרף מסמכים או קבצים רלוונטיים (אופציונלי)", type=['pdf', 'png', 'jpg', 'jpeg'])
        
#         submit = st.form_submit_button("שלח פנייה למנהל / HR")
        
#         if submit:
#             if not name or not personal_id or not report_text:
#                 st.error("⚠️ נא למלא את כל שדות החובה (שם, מספר עובד ותיאור הפנייה).")
            
#             elif not utils.is_valid_employee_id(personal_id):
#                 st.error("❌ מספר עובד לא תקין. יש להזין 5 עד 8 ספרות.")
            
#             elif len(report_text) < 15:
#                 st.warning("📝 תיאור הפנייה קצר מדי. אנא פרט/י מעט יותר עבור ניתוח ה-AI.")
            
#             else:
#                 with st.spinner("ה-AI מנתח את הפנייה..."):
#                     try:
#                         saved_path = utils.save_uploaded_file(uploaded_file)
#                         res = ai.analyze_report(report_text)
                        
#                         if res:
#                             cat_map = {"Financial": "פיננסי", "Career": "קריירה", "Family": "משפחתי", "Mental": "נפשי/רווחה", "Logistics": "לוגיסטי", "Medical": "רפואי"}
#                             entry = {
#                                 "תאריך": datetime.now().strftime("%d/%m/%Y %H:%M"),
#                                 "שם": name.strip(), 
#                                 "מספר אישי": personal_id.strip(),
#                                 "מחלקה": department,
#                                 "קטגוריה": cat_map.get(res['category'], res['category']),
#                                 "דחיפות": res['urgency'], 
#                                 "רמת דיוק": res['confidence'],
#                                 "תקציר": res['summary'], 
#                                 "המלצה": res['action_item'],
#                                 "טקסט_מקור": report_text, 
#                                 "sentiment": res.get('sentiment', 3),
#                                 "file_path": saved_path 
#                             }
#                             db.save_to_db(entry)
#                             st.success("✅ הפנייה נשמרה במערכת ותועבר לטיפול צוות ה-HR.")

#                             if entry['דחיפות'] >= 8:
#                                 alert_text = (
#                                     f"🚨 <b>פנייה דחופה התקבלה!</b>\n\n"
#                                     f"👤 <b>עובד:</b> {entry['שם']} ({entry['מחלקה']})\n"
#                                     f"🆔 <b>מספר עובד:</b> {entry['מספר אישי']}\n"
#                                     f"⚠️ <b>רמת דחיפות:</b> {entry['דחיפות']}/10\n"
#                                     f"📝 <b>תקציר:</b> {entry['תקציר']}"
#                                 )
#                                 utils.send_telegram_alert(alert_text)
#                         else:
#                             st.error("מכסת ה-AI הסתיימה. נסה שנית בעוד דקה.")
#                     except Exception as e:
#                         st.error(f"שגיאה בעיבוד הנתונים: {e}")

# # --- ממשק מנהל / HR ---
# elif mode == "🔐 כניסת מנהל / HR":
#     if access_granted:
#         tab_main, tab_charts, tab_pdf, tab_logs, tab_ask = st.tabs([
#             "📊 לוח בקרה", 
#             "📈 ניתוח ויזואלי", 
#             "📄 דוח מנהלים PDF",
#             "📜 לוגי כניסה ופעולות", 
#             "💬 שאל את הנתונים"
#         ])
        
#         df_raw = db.load_all_reports()

#         with tab_main:
#             st.header("📊 לוח ניהול רווחה ומשאבי אנוש")
#             if not df_raw.empty:
#                 critical_reports = df_raw[(df_raw['urgency'] >= 9) & (df_raw['status'] == 'חדש')]
#                 if not critical_reports.empty:
#                     st.subheader("🚨 פניות דחופות לטיפול מיידי")
#                     for _, row in critical_reports.iterrows():
#                         with st.container(border=True):
#                             c1, c2 = st.columns([1, 4])
#                             with c1:
#                                 st.error(f"ID: {row['id']}")
#                                 st.write(f"⚠️ דחיפות: **{row['urgency']}/10**")
#                             with c2:
#                                 dept_display = f" | 🏢 מחלקה: {row['department']}" if 'department' in row and row['department'] else ""
#                                 st.write(f"👤 **עובד:** {row['name']} ({row['personal_id']}){dept_display}")
#                                 st.write(f"📝 **תקציר:** {row['summary']}")
#                                 if row['file_path']:
#                                     with open(row['file_path'], "rb") as f:
#                                         st.download_button(f"📥 הורד קובץ מצורף פנייה {row['id']}", f, file_name=os.path.basename(row['file_path']))

#                 st.divider()
#                 m1, m2, m3, m4 = st.columns(4)
#                 m1.metric("סה-כ פניות", len(df_raw))
#                 m2.metric("בטיפול", len(df_raw[df_raw['status'] == 'בטיפול']))
#                 m3.metric("דחיפות ממוצעת", f"{round(df_raw['urgency'].mean(), 1)}/10")
#                 m4.metric("מדד שביעות רצון (1-5)", f"{round(df_raw['sentiment'].mean(), 1)}")

#                 st.divider()
#                 st.subheader("⚙️ ניהול ועדכון פנייה (ציר זמן)")
#                 col_id, col_stat, col_note = st.columns([1, 1, 3])
#                 with col_id:
#                     selected_id = st.selectbox("בחר מזהה (ID):", df_raw['id'].sort_values(ascending=False), key="update_id")
                
#                 current_row = df_raw[df_raw['id'] == selected_id].iloc[0]
#                 with col_stat:
#                     new_s = st.selectbox("סטטוס חדש:", ["חדש", "בטיפול", "סגור"], 
#                                          index=["חדש", "בטיפול", "סגור"].index(current_row['status']))
#                 with col_note:
#                     note = st.text_input("הוסף הערה לתיעוד (למשל: 'שוחחתי עם העובד והופנה לייעוץ'):")
                
#                 if st.button("בצע עדכון ותיעוד"):
#                     if note:
#                         db.update_status_with_note(selected_id, new_s, note)
#                         utils.log_access("עדכון פנייה", f"פנייה {selected_id} עודכנה ל-{new_s}")
#                         st.success(f"פנייה {selected_id} עודכנה בהצלחה!")
#                         st.rerun()
#                     else:
#                         st.warning("אנא כתוב הערה כדי לתעד את הפעולה בציר הזמן.")

#                 if current_row['file_path']:
#                     st.info(f"📎 פנייה זו כוללת קובץ מצורף.")
#                     with open(current_row['file_path'], "rb") as f:
#                         st.download_button("📥 לחץ כאן להורדת הקובץ", f, file_name=os.path.basename(current_row['file_path']))

#                 with st.expander(f"🕒 צפה בציר זמן (Audit Trail) עבור פנייה {selected_id}"):
#                     st.text(current_row['history'] if current_row['history'] else "אין תיעוד זמין.")

#                 st.divider()
#                 with st.expander("🔍 כלי חיפוש וסינון פניות (כולל סינון מחלקות)"):
#                     col_s, col_d, col_c, col_st = st.columns([2, 1, 1, 1])
#                     search_query = col_s.text_input("חיפוש חופשי (שם, מזהה, תוכן):")
                    
#                     available_depts = ["הכל"] + sorted(df_raw['department'].unique().tolist()) if 'department' in df_raw.columns else ["הכל"]
#                     sel_dept = col_d.selectbox("מחלקה:", available_depts)
                    
#                     sel_cat = col_c.selectbox("קטגוריה:", ["הכל"] + sorted(df_raw['category'].unique().tolist()))
#                     sel_stat = col_st.selectbox("סטטוס:", ["הכל"] + sorted(df_raw['status'].unique().tolist()))

#                 df = df_raw.copy()
#                 if search_query:
#                     df = df[df.apply(lambda r: search_query.lower() in str(r['name']).lower() or search_query in str(r['personal_id']) or search_query.lower() in str(r['original_text']).lower(), axis=1)]
#                 if sel_dept != "הכל": 
#                     df = df[df['department'] == sel_dept]
#                 if sel_cat != "הכל": 
#                     df = df[df['category'] == sel_cat]
#                 if sel_stat != "הכל": 
#                     df = df[df['status'] == sel_stat]

#                 st.subheader(f"📋 רשימת פניות ({len(df)})")
#                 display_df = df.drop(columns=['history', 'file_path'])
#                 styled_df = display_df.style.background_gradient(subset=['urgency'], cmap='OrRd', vmin=1, vmax=10)
#                 st.dataframe(styled_df, use_container_width=True)

#                 csv = df.to_csv(index=False).encode('utf-8-sig')
#                 st.download_button("📥 הורד דו-ח CSV מלא", csv, "teamcare_report.csv")
#             else:
#                 st.info("אין פניות במערכת כרגע.")
        
#         with tab_charts:
#             charts_utils.display_visual_analysis(df_raw)

#         with tab_pdf:
#             st.header("📄 מחולל דוחות מנהלים (PDF)")
#             st.write("הפק דוח סיכום ארגוני מקצועי הכולל מדדים מרכזיים ופניות אחרונות מוכן להנהלה.")
#             if not df_raw.empty:
#                 if st.button("הפק דוח PDF עכשיו"):
#                     pdf_path = pdf_utils.generate_pdf_summary(df_raw)
#                     with open(pdf_path, "rb") as f:
#                         st.download_button(
#                             "📥 הורד את הדוח המוכן (PDF)", 
#                             f, 
#                             file_name="TeamCare_Executive_Report.pdf", 
#                             mime="application/pdf"
#                         )
#             else:
#                 st.warning("אין נתונים להפקת דוח.")

#         with tab_logs:
#             st.subheader("📜 היסטוריית כניסות ופעולות")
#             logs_df = db.load_access_logs()
#             if not logs_df.empty:
#                 st.dataframe(logs_df, use_container_width=True)

#         with tab_ask:
#             st.header("💬 צ'אט תובנות AI על נתוני הארגון")
#             st.write("ניהול שיחה אינטראקטיבית עם ה-AI על נתוני הפניות והמגמות בארגון.")
            
#             # אתחול היסטוריית הצ'אט ב-session state אם אינה קיימת
#             if "chat_history" not in st.session_state:
#                 st.session_state.chat_history = []
#             if "ai_chat_session" not in st.session_state and not df_raw.empty:
#                 st.session_state.ai_chat_session = ai.create_chat_session(df_raw)

#             # כפתור איפוס שיחה
#             if st.button("🔄 התחל שיחה מחדש"):
#                 st.session_state.chat_history = []
#                 if not df_raw.empty:
#                     st.session_state.ai_chat_session = ai.create_chat_session(df_raw)
#                 st.rerun()

#             # הצגת הודעות קודמות בצ'אט
#             for message in st.session_state.chat_history:
#                 with st.chat_message(message["role"]):
#                     st.markdown(message["content"])

#             # קבלת קלט חדש מהמשתמש
#             if prompt := st.chat_input("שאל את ה-AI על הפניות, המגמות או המלצות לטיפול..."):
#                 # הצגת הודעת המשתמש מיד
#                 st.session_state.chat_history.append({"role": "user", "content": prompt})
#                 with st.chat_message("user"):
#                     st.markdown(prompt)

#                 # קבלת תשובה ממוח ה-AI
#                 with st.chat_message("assistant"):
#                     with st.spinner("מעבד תובנות..."):
#                         if "ai_chat_session" in st.session_state and st.session_state.ai_chat_session:
#                             try:
#                                 response = st.session_state.ai_chat_session.send_message(prompt)
#                                 ai_response = response.text
#                             except Exception as e:
#                                 ai_response = f"שגיאה בקבלת מענה מה-AI: {e}"
#                         else:
#                             ai_response = "אין נתונים זמינים או שסשן הצ'אט אינו פעיל."
                        
#                         st.markdown(ai_response)
#                         st.session_state.chat_history.append({"role": "assistant", "content": ai_response})
#                         utils.log_access("צ'אט AI", f"שאלה: {prompt}")
#     else:
#         st.warning("אנא הזן קוד גישה כדי לצפות במידע רגיש.")













import streamlit as st
import pandas as pd
import os
from datetime import datetime
import database as db
import ai_engine as ai
import utils
import style_utils 
import charts_utils 
import pdf_utils 
from dotenv import load_dotenv

load_dotenv()

ADMIN_CODE = os.getenv("ADMIN_CODE", "NONE_SET")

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
        admin_code = st.text_input("קוד גישה", type="password")
        if admin_code == ADMIN_CODE: 
            if not st.session_state.get('logged_in', False):
                utils.log_access("כניסה מוצלחת")
                st.session_state['logged_in'] = True
            access_granted = True
            st.success("גישה מאושרת")
        elif admin_code != "":
            utils.log_access("ניסיון כשל", "הוזן קוד שגוי")
            st.error("קוד שגוי")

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
                                    f"👤 <b>עובד:</b> {entry['שם']} ({entry['מחלקה']})\n"
                                    f"🆔 <b>מספר עובד:</b> {entry['מספר אישי']}\n"
                                    f"⚠️ <b>רמת דחיפות:</b> {entry['דחיפות']}/10\n"
                                    f"📝 <b>תקציר:</b> {entry['תקציר']}"
                                )
                                utils.send_telegram_alert(alert_text)
                        else:
                            st.error("מכסת ה-AI הסתיימה. נסה שנית בעוד דקה.")
                    except Exception as e:
                        st.error(f"שגיאה בעיבוד הנתונים: {e}")

# --- ממשק מנהל / HR ---
elif mode == "🔐 כניסת מנהל / HR":
    if access_granted:
        tab_main, tab_charts, tab_pdf, tab_logs, tab_ask = st.tabs([
            "📊 לוח בקרה", 
            "📈 ניתוח ויזואלי", 
            "📄 דוח מנהלים PDF",
            "📜 לוגי כניסה ופעולות", 
            "💬 שאל את הנתונים"
        ])
        
        df_raw = db.load_all_reports()

        with tab_main:
            st.header("📊 לוח ניהול רווחה ומשאבי אנוש")
            if not df_raw.empty:
                critical_reports = df_raw[(df_raw['urgency'] >= 9) & (df_raw['status'] == 'חדש')]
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
                                    with open(row['file_path'], "rb") as f:
                                        st.download_button(f"📥 הורד קובץ מצורף פנייה {row['id']}", f, file_name=os.path.basename(row['file_path']))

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
                    st.info(f"📎 פנייה זו כוללת קובץ מצורף.")
                    with open(current_row['file_path'], "rb") as f:
                        st.download_button("📥 לחץ כאן להורדת הקובץ", f, file_name=os.path.basename(current_row['file_path']))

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

        with tab_logs:
            st.subheader("📜 היסטוריית כניסות ופעולות")
            logs_df = db.load_access_logs()
            if not logs_df.empty:
                st.dataframe(logs_df, use_container_width=True)

        with tab_ask:
            st.header("💬 צ'אט תובנות AI על נתוני הארגון")
            st.write("ניהול שיחה אינטראקטיבית עם ה-AI על נתוני הפניות והמגמות בארגון.")
            
            # אתחול היסטוריית הצ'אט ב-session state אם אינה קיימת
            if "chat_history" not in st.session_state:
                st.session_state.chat_history = []
            if "ai_chat_session" not in st.session_state and not df_raw.empty:
                st.session_state.ai_chat_session = ai.create_chat_session(df_raw)

            # כפתור איפוס שיחה
            if st.button("🔄 התחל שיחה מחדש"):
                st.session_state.chat_history = []
                if not df_raw.empty:
                    st.session_state.ai_chat_session = ai.create_chat_session(df_raw)
                st.rerun()

            # הצגת הודעות קודמות בצ'אט
            for message in st.session_state.chat_history:
                with st.chat_message(message["role"]):
                    st.markdown(message["content"])

            # טופס הזנה שמופיע באופן טבעי בסוף ההיסטוריה
            with st.form(key="chat_form", clear_on_submit=True):
                prompt = st.text_input("שאל את ה-AI על הפניות, המגמות או המלצות לטיפול...")
                submit_chat = st.form_submit_button("שלח שאלה")

            if submit_chat and prompt:
                st.session_state.chat_history.append({"role": "user", "content": prompt})
                
                if "ai_chat_session" in st.session_state and st.session_state.ai_chat_session:
                    try:
                        response = st.session_state.ai_chat_session.send_message(prompt)
                        ai_response = response.text
                    except Exception as e:
                        ai_response = f"שגיאה בקבלת מענה מה-AI: {e}"
                else:
                    ai_response = "אין נתונים זמינים או שסשן הצ'אט אינו פעיל."
                
                st.session_state.chat_history.append({"role": "assistant", "content": ai_response})
                utils.log_access("צ'אט AI", f"שאלה: {prompt}")
                st.rerun()
    else:
        st.warning("אנא הזן קוד גישה כדי לצפות במידע רגיש.")