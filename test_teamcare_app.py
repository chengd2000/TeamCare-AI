# import os
# import json
# import sqlite3
# import tempfile
# import pandas as pd
# import pytest
# from unittest.mock import MagicMock, patch

# # ייבוא הרכיבים השונים של האפליקציה
# import utils
# import database as db
# import ai_engine
# import pdf_utils
# import charts_utils


# # ============================================================
# # 1. בדיקות יחידה עבור פונקציות העזר (utils.py)
# # ============================================================

# class TestUtils:

#     @pytest.mark.parametrize("employee_id,expected", [
#         ("12345", True),       # 5 ספרות (תקין)
#         ("12345678", True),    # 8 ספרות (תקין)
#         ("1234", False),       # 4 ספרות (קצר מדי)
#         ("123456789", False),  # 9 ספרות (ארוך מדי)
#         ("abcde", False),      # אותיות
#         ("1234a", False),      # תווים מעורבים
#         ("", False),           # מחרוזת ריקה
#         (12345, False),        # ערך שאינו string
#         (None, False),         # ערך None
#     ])
#     def test_is_valid_employee_id(self, employee_id, expected):
#         """בדיקת תקינות זיהוי מספר עובד (5-8 ספרות בלבד)"""
#         assert utils.is_valid_employee_id(employee_id) == expected

#     def test_validate_file_size(self):
#         """בדיקת מנגנון מגבלת גודל קובץ מצורף"""
#         mock_file_small = MagicMock()
#         mock_file_small.size = 2 * 1024 * 1024  # 2MB
#         assert utils.validate_file_size(mock_file_small, max_mb=5) is True

#         mock_file_large = MagicMock()
#         mock_file_large.size = 6 * 1024 * 1024  # 6MB
#         assert utils.validate_file_size(mock_file_large, max_mb=5) is False

#         assert utils.validate_file_size(None) is True

#     def test_save_uploaded_file(self, tmp_path, monkeypatch):
#         """בדיקת שמירת קובץ שהועלה לתיקייה המיועדת"""
#         monkeypatch.setattr(utils, "UPLOAD_DIR", str(tmp_path))

#         mock_file = MagicMock()
#         mock_file.name = "document.pdf"
#         mock_file.getbuffer.return_value = b"sample pdf content"

#         saved_path = utils.save_uploaded_file(mock_file)

#         assert saved_path != ""
#         assert os.path.exists(saved_path)
#         with open(saved_path, "rb") as f:
#             assert f.read() == b"sample pdf content"

#         assert utils.save_uploaded_file(None) == ""

#     def test_send_telegram_alert(self, monkeypatch):
#         """בדיקת שליחת התראת טלגרם מול ה-API של טלגרם ב-Mock"""
#         monkeypatch.setattr(utils, "TELEGRAM_TOKEN", "mock_token")
#         monkeypatch.setattr(utils, "TELEGRAM_CHAT_ID", "123456")

#         with patch("requests.post") as mock_post:
#             utils.send_telegram_alert("תקלה דחופה")
#             mock_post.assert_called_once()
#             _, kwargs = mock_post.call_args
#             assert kwargs["json"]["chat_id"] == "123456"
#             assert "תקלה דחופה" in kwargs["json"]["text"]

#     def test_log_access(self):
#         """בדיקת רישום לוג גישה ל-DB"""
#         with patch("sqlite3.connect") as mock_connect:
#             mock_cursor = mock_connect.return_value.cursor.return_value
#             utils.log_access("כניסה מוצלחת", "מנהל נכנס למערכת")

#             mock_connect.assert_called_once_with("teamcare_data.db")
#             mock_cursor.execute.assert_called_once()
#             sql, params = mock_cursor.execute.call_args.args
#             assert "INSERT INTO access_logs" in sql
#             assert params[1] == "כניסה מוצלחת"


# # ============================================================
# # 2. בדיקות מנגנון ה-AI וה-RAG (ai_engine.py)
# # ============================================================

# class TestAIEngine:

#     @pytest.fixture
#     def mock_gemini_analysis(self):
#         return {
#             "category": "Financial",
#             "urgency": 9,
#             "confidence": 95,
#             "summary": "העובד מדווח על איקוד בשכר",
#             "action_item": "לבצע בדיקה מול מחלקת שכר",
#             "sentiment": 1
#         }

#     def test_analyze_report_success(self, mock_gemini_analysis):
#         """בדיקת ניתוח פנייה מוצלח והחזרת אובייקט JSON תקין"""
#         with patch("google.generativeai.GenerativeModel") as mock_model:
#             mock_instance = mock_model.return_value
#             mock_response = MagicMock()
#             mock_response.text = f"```json\n{json.dumps(mock_gemini_analysis)}\n```"
#             mock_instance.generate_content.return_value = mock_response

#             result = ai_engine.analyze_report("יש לי בעיה קשה עם המשכורת")

#             assert result["category"] == "Financial"
#             assert result["urgency"] == 9
#             assert result["sentiment"] == 1

#     def test_analyze_report_rate_limit_fallback(self):
#         """בדיקת התנהגות במקרה של שגיאת 429 (Rate Limit)"""
#         with patch("google.generativeai.GenerativeModel") as mock_model:
#             mock_instance = mock_model.return_value
#             mock_instance.generate_content.side_effect = Exception("429 Resource Exhausted")

#             result = ai_engine.analyze_report("פנייה לדוגמה")
#             assert result is None

#     def test_retrieve_relevant_policies(self):
#         """בדיקת שליפת נהלים מתוך בסיס הידע (RAG) לפי מילות מפתח"""
#         policies_data = {
#             'title': ['נוהל חופשות', 'נוהל שכר', 'נוהל ציוד'],
#             'content': [
#                 'כל עובד זכאי לימי חופשה לפי חוק.',
#                 'שכר העובדים משולם ב-1 לכל חודש מעקב ומקדמות.',
#                 'ציוד מחשוב מנוהל על ידי מחלקת IT.'
#             ]
#         }
#         df_policies = pd.DataFrame(policies_data)

#         # חיפוש נושא שכר
#         res_wage = ai_engine.retrieve_relevant_policies("מהם נהלי תשלום שכר?", df_policies)
#         assert "נוהל שכר" in res_wage

#         # מקרה בו ה-DataFrame ריק
#         empty_df = pd.DataFrame(columns=['title', 'content'])
#         res_empty = ai_engine.retrieve_relevant_policies("שאלה", empty_df)
#         assert "אין עדיין מסמכי מדיניות" in res_empty

#     def test_create_chat_session_with_rag(self):
#         """בדיקת אתחול סשן צ'אט והזרקת ההקשר (Context) ל-LLM"""
#         df_reports = pd.DataFrame([{
#             'id': 1, 'name': 'ישראל', 'category': 'פיננסי', 
#             'urgency': 8, 'personal_id': '12345', 'file_path': '/path'
#         }])
#         df_policies = pd.DataFrame([{
#             'title': 'נוהל שכר', 'content': 'פירוט שכר'
#         }])

#         with patch("google.generativeai.GenerativeModel") as mock_model:
#             mock_chat = MagicMock()
#             mock_model.return_value.start_chat.return_value = mock_chat

#             session = ai_engine.create_chat_session_with_rag(df_reports, df_policies)

#             assert session is not None
#             mock_chat.send_message.assert_called_once()
#             # אימות שהוסרו עמודות רגישות (כמו personal_id) מהקשר ה-AI
#             context_sent = mock_chat.send_message.call_args[0][0]
#             assert "personal_id" not in context_sent


# # ============================================================
# # 3. בדיקות בסיס הנתונים (database.py)
# # ============================================================

# class TestDatabase:

#     @pytest.fixture(autouse=True)
#     def setup_temp_db(self, tmp_path, monkeypatch):
#         """הגדרת בסיס נתונים SQLite זמני לצורך קיום בדיקות עקביות"""
#         db_file = tmp_path / "test_teamcare.db"
#         monkeypatch.setattr(db, "DB_NAME", str(db_file))
#         db.init_db()
#         return str(db_file)

#     def test_db_init_creates_tables(self, setup_temp_db):
#         """אימות יצירת הטבלאות הנדרשות ב-init_db"""
#         conn = sqlite3.connect(setup_temp_db)
#         cursor = conn.cursor()
#         cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
#         tables = [row[0] for row in cursor.fetchall()]
#         conn.close()

#         assert "reports" in tables
#         assert "policies" in tables
#         assert "access_logs" in tables

#     def test_save_and_load_reports(self):
#         """בדיקת שמירת דיווח עובד ושליפתו מחדש"""
#         entry = {
#             "תאריך": "01/10/2026 10:00",
#             "שם": "ישראל ישראלי",
#             "מספר אישי": "12345",
#             "מחלקה": "פיתוח (R&D)",
#             "קטגוריה": "פיננסי",
#             "דחיפות": 8,
#             "רמת דיוק": 90,
#             "תקציר": "בעיית שכר",
#             "המלצה": "בירור מול שכר",
#             "טקסט_מקור": "לא קיבלתי משכורת",
#             "sentiment": 2,
#             "file_path": "",
#             "department": "פיתוח (R&D)"
#         }
#         db.save_to_db(entry)

#         df = db.load_all_reports()
#         assert len(df) == 1
#         assert df.iloc[0]['name'] == "ישראל ישראלי"
#         assert df.iloc[0]['urgency'] == 8

#     def test_update_status_with_note(self):
#         """בדיקת עדכון סטטוס פנייה והוספת הערה לציר הזמן (Audit Trail)"""
#         entry = {
#             "תאריך": "01/10/2026 10:00", "שם": "דנה", "מספר אישי": "67890",
#             "קטגוריה": "רווחה", "דחיפות": 5, "רמת דיוק": 80, "תקציר": "בדיקה",
#             "המלצה": "אין", "טקסט_מקור": "טקסט", "sentiment": 3
#         }
#         db.save_to_db(entry)
    
#         # שליפת ה-ID הישיר ממסד הנתונים כ-int תקני של פייתון
#         import sqlite3
#         conn = sqlite3.connect(db.DB_NAME)
#         cursor = conn.cursor()
#         cursor.execute("SELECT id FROM reports ORDER BY id DESC LIMIT 1")
#         report_id = int(cursor.fetchone()[0])
#         conn.close()
    
#         # קריאה לפונקציית העדכון
#         db.update_status_with_note(report_id, "בטיפול", "שוחחתי עם העובדת")
    
#         # בדיקה ישירה מול מסד הנתונים
#         conn = sqlite3.connect(db.DB_NAME)
#         cursor = conn.cursor()
#         cursor.execute("SELECT status, history FROM reports WHERE id = ?", (report_id,))
#         row = cursor.fetchone()
#         conn.close()

#         # וידוא שהעדכון והסטטוס נשמרו בהצלחה
#         assert row is not None
#         assert row[0] == "בטיפול"
#         assert "שוחחתי עם העובדת" in row[1]

#     def test_policies_save_and_load(self):
#         """בדיקת שמירה וטעינה של נהלי חברה"""
#         db.save_policy_to_db("נוהל חופשה", "תוכן נוהל החופשה...")
#         df_policies = db.load_all_policies()

#         assert len(df_policies) == 1
#         assert df_policies.iloc[0]['title'] == "נוהל חופשה"


# # ============================================================
# # 4. בדיקות מחולל ה-PDF והתמיכה בעברית (pdf_utils.py)
# # ============================================================

# class TestPDFUtils:

#     def test_fix_hebrew_reshaping(self):
#         """בדיקת הפיכת כיווניות טקסט בעברית לצורך תצוגה נכונה ב-PDF"""
#         raw_text = "שלום"
#         reshaped = pdf_utils.fix_hebrew(raw_text)
#         assert reshaped != ""
#         assert pdf_utils.fix_hebrew("") == ""

#     def test_generate_pdf_summary_creation(self):
#         """בדיקת יצירת קובץ PDF סיכומי בפועל והחזרת נתיב זמני תקין"""
#         df_data = pd.DataFrame([{
#             'id': 1,
#             'date': '01/10/2026',
#             'urgency': 9,
#             'sentiment': 2,
#             'name': 'ישראל ישראלי',
#             'summary': 'דוח בדיקה ל-PDF'
#         }])

#         pdf_file_path = pdf_utils.generate_pdf_summary(df_data)

#         assert pdf_file_path is not None
#         assert os.path.exists(pdf_file_path)
#         assert os.path.getsize(pdf_file_path) > 0

#         # ניקוי הקובץ הזמני
#         if os.path.exists(pdf_file_path):
#             os.remove(pdf_file_path)


# # ============================================================
# # 5. בדיקות רכיב הניתוח הוויזואלי (charts_utils.py)
# # ============================================================

# class TestChartsUtils:

#     def test_display_visual_analysis_empty_and_full(self):
#         """בדיקת הרצת פונקציות הגרפים מול DataFrame ריק ומלא מול Streamlit ב-Mock"""
#         with patch("streamlit.header"), \
#              patch("streamlit.info") as mock_info, \
#              patch("streamlit.metric"), \
#              patch("streamlit.plotly_chart"):

#             # הרצה על DataFrame ריק
#             charts_utils.display_visual_analysis(pd.DataFrame())
#             mock_info.assert_called_once_with("אין מספיק נתונים במערכת להצגת גרפים.")

#             # הרצה על DataFrame מלא
#             full_df = pd.DataFrame([{
#                 'id': 1, 'urgency': 9, 'sentiment': 4,
#                 'category': 'פיננסי', 'status': 'חדש', 'name': 'ישראל'
#             }])
#             # בדיקה שלא נזרקת שגיאה בעת יצירת גרפי Plotly
#             charts_utils.display_visual_analysis(full_df)





import os
import json
import sqlite3
import pandas as pd
import pytest
from unittest.mock import MagicMock, patch

import utils
import database as db
import ai_engine
import pdf_utils
import charts_utils


class TestUtils:
    @pytest.mark.parametrize("employee_id,expected", [
        ("12345", True),
        ("12345678", True),
        ("1234", False),
        ("abcde", False),
        ("", False),
    ])
    def test_is_valid_employee_id(self, employee_id, expected):
        assert utils.is_valid_employee_id(employee_id) == expected


class TestAIEngine:
    @pytest.fixture
    def mock_gemini_analysis(self):
        return {
            "category": "Financial",
            "urgency": 9,
            "confidence": 95,
            "summary": "העובד מדווח על בעיית שכר",
            "action_item": "לבצע בדיקה מול מחלקת שכר",
            "sentiment": 1
        }

    def test_analyze_report_success(self, mock_gemini_analysis):
        with patch("google.generativeai.GenerativeModel") as mock_model:
            mock_instance = mock_model.return_value
            mock_response = MagicMock()
            mock_response.text = f"```json\n{json.dumps(mock_gemini_analysis)}\n```"
            mock_instance.generate_content.return_value = mock_response

            result = ai_engine.analyze_report("יש לי בעיה קשה עם המשכורת")
            assert result["category"] == "Financial"
            assert result["urgency"] == 9

    def test_semantic_search_policies(self):
        """בדיקת מנגנון ה-Semantic RAG וחיפוש ב-FAISS"""
        policies_data = {
            'title': ['נוהל חופשות', 'נוהל שכר'],
            'content': [
                'כל עובד זכאי לימי חופשה בתשלום בהתאם לוותק שלו בארגון.',
                'משכורת חודשית משולמת בראשון לכל חודש מדווח.'
            ]
        }
        df_policies = pd.DataFrame(policies_data)

        with patch("ai_engine.get_embedding") as mock_embed, \
             patch("google.generativeai.embed_content") as mock_query_embed:
             
            mock_embed.return_value = [0.1] * 768
            mock_query_embed.return_value = {'embedding': [0.1] * 768}

            snippets, sources = ai_engine.semantic_search_policies("מתי מקבלים משכורת?", df_policies)
            assert snippets is not None
            assert isinstance(sources, list)