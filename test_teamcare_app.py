import os
import json
import sqlite3
import tempfile
import pandas as pd
import pytest
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch
from langchain_core.messages import AIMessage
from langchain_core.tools import tool

# ייבוא הרכיבים השונים של האפליקציה
import utils
import database as db
import ai_engine
import pdf_utils
import charts_utils
import tools as ai_tools


# ============================================================
# 1. בדיקות יחידה עבור פונקציות העזר (utils.py)
# ============================================================

class TestUtils:

    @pytest.mark.parametrize("employee_id,expected", [
        ("12345", True),       # 5 ספרות (תקין)
        ("12345678", True),    # 8 ספרות (תקין)
        ("1234", False),       # 4 ספרות (קצר מדי)
        ("123456789", False),  # 9 ספרות (ארוך מדי)
        ("abcde", False),      # אותיות
        ("1234a", False),      # תווים מעורבים
        ("", False),           # מחרוזת ריקה
        (12345, False),        # ערך שאינו string
        (None, False),         # ערך None
    ])
    def test_is_valid_employee_id(self, employee_id, expected):
        """בדיקת תקינות זיהוי מספר עובד (5-8 ספרות בלבד)"""
        assert utils.is_valid_employee_id(employee_id) == expected

    def test_validate_file_size(self):
        """בדיקת מנגנון מגבלת גודל קובץ מצורף"""
        mock_file_small = MagicMock()
        mock_file_small.size = 2 * 1024 * 1024  # 2MB
        assert utils.validate_file_size(mock_file_small, max_mb=5) is True

        mock_file_large = MagicMock()
        mock_file_large.size = 6 * 1024 * 1024  # 6MB
        assert utils.validate_file_size(mock_file_large, max_mb=5) is False

        assert utils.validate_file_size(None) is True

    def test_save_uploaded_file(self, tmp_path, monkeypatch):
        """בדיקת שמירת קובץ שהועלה לתיקייה המיועדת"""
        monkeypatch.setattr(utils, "UPLOAD_DIR", str(tmp_path))

        mock_file = MagicMock()
        mock_file.name = "document.pdf"
        mock_file.getbuffer.return_value = b"sample pdf content"

        saved_path = utils.save_uploaded_file(mock_file)

        assert saved_path != ""
        assert os.path.exists(saved_path)
        with open(saved_path, "rb") as f:
            assert f.read() == b"sample pdf content"

        assert utils.save_uploaded_file(None) == ""

    def test_send_telegram_alert(self, monkeypatch):
        """בדיקת שליחת התראת טלגרם מול ה-API של טלגרם ב-Mock"""
        monkeypatch.setattr(utils, "TELEGRAM_TOKEN", "mock_token")
        monkeypatch.setattr(utils, "TELEGRAM_CHAT_ID", "123456")

        with patch("requests.post") as mock_post:
            mock_post.return_value.raise_for_status.return_value = None
            assert utils.send_telegram_alert("תקלה דחופה") is True
            mock_post.assert_called_once()
            _, kwargs = mock_post.call_args
            assert kwargs["json"]["chat_id"] == "123456"
            assert "תקלה דחופה" in kwargs["json"]["text"]
            assert kwargs["timeout"] == 10

    def test_send_telegram_alert_reports_http_failure(self, monkeypatch):
        monkeypatch.setattr(utils, "TELEGRAM_TOKEN", "mock_token")
        monkeypatch.setattr(utils, "TELEGRAM_CHAT_ID", "123456")

        with patch("requests.post", side_effect=utils.requests.RequestException("offline")):
            assert utils.send_telegram_alert("תקלה דחופה") is False

    def test_log_access(self):
        """בדיקת רישום לוג גישה ל-DB"""
        with patch("sqlite3.connect") as mock_connect:
            mock_cursor = mock_connect.return_value.cursor.return_value
            utils.log_access("כניסה מוצלחת", "מנהל נכנס למערכת")

            mock_connect.assert_called_once_with("teamcare_data.db")
            mock_cursor.execute.assert_called_once()
            sql, params = mock_cursor.execute.call_args.args
            assert "INSERT INTO access_logs" in sql
            assert params[1] == "כניסה מוצלחת"

    def test_read_attachment_returns_none_when_file_is_missing(self, tmp_path):
        missing_file = tmp_path / "missing.pdf"

        assert utils.read_attachment(str(missing_file)) is None
        assert utils.read_attachment("") is None

    def test_summarize_action_plans_counts_overdue_dates_exactly(self):
        plans = pd.DataFrame(
            [
                {"status": "פתוחה", "due_date": "2026-03-09"},
                {"status": "בטיפול", "due_date": "2026-03-10"},
                {"status": "פתוחה", "due_date": "2026-03-11"},
                {"status": "הושלמה", "due_date": "2026-03-01"},
                {"status": "פתוחה", "due_date": ""},
                {"status": "בטיפול", "due_date": "not-a-date"},
            ]
        )

        assert utils.summarize_action_plans(
            plans, today=datetime(2026, 3, 10).date()
        ) == (5, 1)


# ============================================================
# 2. בדיקות מנגנון ה-AI וה-RAG (ai_engine.py)
# ============================================================

class TestAIEngine:

    @pytest.fixture
    def mock_gemini_analysis(self):
        return {
            "category": "Financial",
            "urgency": 9,
            "confidence": 95,
            "summary": "העובד מדווח על איקוד בשכר",
            "action_item": "לבצע בדיקה מול מחלקת שכר",
            "sentiment": 1
        }

    def test_analyze_report_success(self, mock_gemini_analysis):
        """בדיקת ניתוח פנייה מוצלח והחזרת אובייקט JSON תקין"""
        with patch("ai_engine._create_chat_model") as mock_create_model:
            mock_create_model.return_value.with_structured_output.return_value.invoke.return_value = (
                mock_gemini_analysis
            )

            result = ai_engine.analyze_report("יש לי בעיה קשה עם המשכורת")

            assert result["category"] == "Financial"
            assert result["urgency"] == 9
            assert result["sentiment"] == 1

    def test_analyze_report_rate_limit_fallback(self):
        """בדיקת התנהגות במקרה של שגיאת 429 (Rate Limit)"""
        with patch(
            "ai_engine._create_chat_model",
            side_effect=Exception("429 Resource Exhausted"),
        ), patch("ai_engine.time.sleep"):

            result = ai_engine.analyze_report("פנייה לדוגמה")
            assert result is None

    def test_transcribe_audio_success(self):
        response = AIMessage(content="  שלום   world\n ")
        with patch("ai_engine._create_chat_model") as mock_create_model:
            mock_create_model.return_value.invoke.return_value = response

            result = ai_engine.transcribe_audio(b"sample audio", "audio/webm")

        assert result == "שלום world"
        mock_create_model.return_value.invoke.assert_called_once()
        message = mock_create_model.return_value.invoke.call_args.args[0][0]
        assert message.content[1]["type"] == "audio"
        assert message.content[1]["mime_type"] == "audio/webm"

    @pytest.mark.parametrize("audio_bytes", [None, b""])
    def test_transcribe_audio_empty_input(self, audio_bytes):
        with patch("ai_engine._create_chat_model") as mock_create_model:
            assert ai_engine.transcribe_audio(audio_bytes) == ""

        mock_create_model.assert_not_called()

    def test_transcribe_audio_handles_api_error(self):
        with patch(
            "ai_engine._create_chat_model",
            side_effect=RuntimeError("Gemini unavailable"),
        ):
            assert ai_engine.transcribe_audio(b"sample audio") == ""

    def test_retrieve_relevant_policies(self):
        """בדיקת שליפת נהלים מתוך בסיס הידע (Semantic RAG)"""
        policies_data = {
            'title': ['נוהל חופשות', 'נוהל שכר'],
            'content': [
                'כל עובד זכאי לימי חופשה לפי חוק.',
                'שכר העובדים משולם ב-1 לכל חודש.'
            ]
        }
        df_policies = pd.DataFrame(policies_data)

        with patch("ai_engine.get_embedding", return_value=[1.0, 0.0]):
            res_snippet, sources = ai_engine.semantic_search_policies(
                "מהם נהלי תשלום שכר?", df_policies
            )
        assert "שכר" in res_snippet or "נוהל שכר" in str(sources)

        # מקרה בו ה-DataFrame ריק
        empty_df = pd.DataFrame(columns=['title', 'content'])
        res_empty, sources_empty = ai_engine.semantic_search_policies("שאלה", empty_df)
        assert res_empty == "" or "אין" in res_empty

    def test_policy_index_cache_is_reused_and_refreshed_after_edit_and_delete(
        self, tmp_path, monkeypatch
    ):
        monkeypatch.setattr(db, "DB_NAME", str(tmp_path / "policy_rag.db"))
        db.init_db()
        db.save_policy_to_db("נוהל ישן", "תוכן ישן לנוהל")
        embedding_calls = []

        def fake_embedding(text, task_type="RETRIEVAL_DOCUMENT"):
            embedding_calls.append((text, task_type))
            return [1.0, 0.0]

        monkeypatch.setattr(ai_engine, "get_embedding", fake_embedding)
        first_result, _ = ai_engine.semantic_search_policies("תוכן")
        first_index_embedding_calls = [
            call for call in embedding_calls if call[1] == "RETRIEVAL_DOCUMENT"
        ]
        second_result, _ = ai_engine.semantic_search_policies("תוכן")

        assert "תוכן ישן לנוהל" in first_result
        assert second_result == first_result
        assert [
            call for call in embedding_calls if call[1] == "RETRIEVAL_DOCUMENT"
        ] == first_index_embedding_calls
        assert len(list((tmp_path / "policy_rag.db.policy_index").glob("*.index"))) == 1

        policies = db.load_all_policies()
        policy_id = int(policies.iloc[0]["id"])
        assert db.update_policy_in_db(policy_id, "נוהל מעודכן", "תוכן חדש לנוהל")
        edited_result, _ = ai_engine.semantic_search_policies("תוכן")
        assert "תוכן חדש לנוהל" in edited_result
        assert "תוכן ישן לנוהל" not in edited_result

        assert db.delete_policy_from_db(policy_id)
        deleted_result, deleted_sources = ai_engine.semantic_search_policies("תוכן")
        assert "נוהל מעודכן" not in deleted_result
        assert "תוכן חדש לנוהל" not in deleted_result
        assert deleted_sources == []
        assert not list((tmp_path / "policy_rag.db.policy_index").glob("*.index"))

    def test_policy_search_falls_back_to_lexical_matching(self, tmp_path, monkeypatch):
        monkeypatch.setattr(db, "DB_NAME", str(tmp_path / "lexical_policy.db"))
        policies = pd.DataFrame(
            {
                "title": ["נוהל חופשה"],
                "content": ["עובד רשאי לצאת לחופשה בהתאם לזכאות"],
            }
        )
        monkeypatch.setattr(
            ai_engine,
            "get_embedding",
            MagicMock(side_effect=RuntimeError("embedding service unavailable")),
        )

        result, sources = ai_engine.semantic_search_policies("זכאות חופשה", policies)

        assert "עובד רשאי לצאת לחופשה" in result
        assert "חיפוש סמנטי לא היה זמין" in result
        assert sources == ["נוהל חופשה"]

    def test_agent_tools_are_typed_langchain_tools(self):
        tool_names = {agent_tool.name for agent_tool in ai_tools.AGENT_TOOLS}
        assert {
            "run_sql_query",
            "search_company_policies_rag",
            "run_pandas_analysis",
            "detect_organizational_anomalies",
            "investigate_department_root_cause",
            "generate_comparison_chart",
            "log_action_plan",
            "send_telegram_alert",
        } <= tool_names

    def test_react_agent_runs_tool_and_keeps_intermediate_messages(self):
        @tool
        def lookup_metric(metric: str) -> str:
            """Return a known metric value for this test."""
            return f"{metric}=7"

        class FakeChatModel:
            def bind_tools(self, tools):
                self.tools = tools
                return self

            def invoke(self, messages):
                if getattr(messages[-1], "type", None) == "tool":
                    return AIMessage(content="המדד הוא 7.")
                return AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "name": "lookup_metric",
                            "args": {"metric": "דחיפות"},
                            "id": "metric-call",
                            "type": "tool_call",
                        }
                    ],
                )

        graph = ai_engine.build_agent_graph(
            model=FakeChatModel(), agent_tools=[lookup_metric]
        )
        history = ai_engine.create_chat_history()
        progress = []
        answer = ai_engine.run_agent_turn(
            "בדוק את המדד", history, progress_callback=progress.append, graph=graph
        )

        assert answer == "המדד הוא 7."
        assert [message.type for message in history.messages] == [
            "human",
            "ai",
            "tool",
            "ai",
        ]
        assert len(progress) == 2


# ============================================================
# 3. בדיקות בסיס הנתונים (database.py)
# ============================================================

class TestDatabase:

    @pytest.fixture(autouse=True)
    def setup_temp_db(self, tmp_path, monkeypatch):
        """הגדרת בסיס נתונים SQLite זמני לצורך קיום בדיקות עקביות"""
        db_file = tmp_path / "test_teamcare.db"
        monkeypatch.setattr(db, "DB_NAME", str(db_file))
        db.init_db()
        return str(db_file)

    def test_db_init_creates_tables(self, setup_temp_db):
        """אימות יצירת הטבלאות הנדרשות ב-init_db"""
        conn = sqlite3.connect(setup_temp_db)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [row[0] for row in cursor.fetchall()]

        assert "reports" in tables
        assert "policies" in tables
        assert "access_logs" in tables
        assert "action_plans" in tables
        cursor.execute("SELECT name FROM sqlite_master WHERE type='index';")
        indexes = {row[0] for row in cursor.fetchall()}
        conn.close()
        assert "idx_reports_department_status" in indexes
        assert "idx_action_plans_status_due_date" in indexes

    def test_save_and_load_reports(self):
        """בדיקת שמירת דיווח עובד ושליפתו מחדש"""
        entry = {
            "תאריך": "01/10/2026 10:00",
            "שם": "ישראל ישראלי",
            "מספר אישי": "12345",
            "מחלקה": "פיתוח (R&D)",
            "קטגוריה": "פיננסי",
            "דחיפות": 8,
            "רמת דיוק": 90,
            "תקציר": "בעיית שכר",
            "המלצה": "בירור מול שכר",
            "טקסט_מקור": "לא קיבלתי משכורת",
            "sentiment": 2,
            "file_path": "",
            "department": "פיתוח (R&D)"
        }
        db.save_to_db(entry)

        df = db.load_all_reports()
        assert len(df) == 1
        assert df.iloc[0]['name'] == "ישראל ישראלי"
        assert df.iloc[0]['urgency'] == 8

    def test_update_status_with_note(self):
        """בדיקת עדכון סטטוס פנייה והוספת הערה לציר הזמן (Audit Trail)"""
        entry = {
            "תאריך": "01/10/2026 10:00", "שם": "דנה", "מספר אישי": "67890",
            "קטגוריה": "רווחה", "דחיפות": 5, "רמת דיוק": 80, "תקציר": "בדיקה",
            "המלצה": "אין", "טקסט_מקור": "טקסט", "sentiment": 3
        }
        db.save_to_db(entry)
    
        # שליפת ה-ID הישיר ממסד הנתונים כ-int תקני של פייתון
        conn = sqlite3.connect(db.DB_NAME)
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM reports ORDER BY id DESC LIMIT 1")
        report_id = int(cursor.fetchone()[0])
        conn.close()
    
        # קריאה לפונקציית העדכון
        db.update_status_with_note(report_id, "בטיפול", "שוחחתי עם העובדת")
    
        # בדיקה ישירה מול מסד הנתונים
        conn = sqlite3.connect(db.DB_NAME)
        cursor = conn.cursor()
        cursor.execute("SELECT status, history FROM reports WHERE id = ?", (report_id,))
        row = cursor.fetchone()
        conn.close()

        # וידוא שהעדכון והסטטוס נשמרו בהצלחה
        assert row is not None
        assert row[0] == "בטיפול"
        assert "שוחחתי עם העובדת" in row[1]

    def test_policies_save_and_load(self):
        """בדיקת שמירה וטעינה של נהלי חברה"""
        db.save_policy_to_db("נוהל חופשה", "תוכן נוהל החופשה...")
        df_policies = db.load_all_policies()

        assert len(df_policies) == 1
        assert df_policies.iloc[0]['title'] == "נוהל חופשה"

    def test_policy_update_and_delete(self):
        db.save_policy_to_db("נוהל מקורי", "תוכן מקורי")
        original_policy = db.load_all_policies().iloc[0]
        policy_id = int(original_policy["id"])
        original_uploaded_date = original_policy["uploaded_date"]
        assert pd.isna(original_policy["updated_date"])

        assert db.update_policy_in_db(policy_id, "נוהל מעודכן", "תוכן מעודכן")
        updated_policy = db.load_all_policies().iloc[0]
        assert updated_policy["title"] == "נוהל מעודכן"
        assert updated_policy["content"] == "תוכן מעודכן"
        assert updated_policy["uploaded_date"] == original_uploaded_date
        assert isinstance(updated_policy["updated_date"], str)
        assert updated_policy["updated_date"]
        assert not db.update_policy_in_db(policy_id + 100, "חסר", "חסר")

        assert db.delete_policy_from_db(policy_id)
        assert db.load_all_policies().empty
        assert not db.delete_policy_from_db(policy_id)

    def test_db_init_migrates_updated_date_for_existing_policies(
        self, tmp_path, monkeypatch
    ):
        legacy_db = tmp_path / "legacy_teamcare.db"
        with sqlite3.connect(legacy_db) as conn:
            conn.execute(
                """CREATE TABLE policies (
                       id INTEGER PRIMARY KEY AUTOINCREMENT,
                       title TEXT,
                       content TEXT,
                       uploaded_date TEXT
                   )"""
            )
            conn.execute(
                """INSERT INTO policies (title, content, uploaded_date)
                   VALUES (?, ?, ?)""",
                ("נוהל קיים", "תוכן קיים", "01/01/2020 10:00"),
            )

        monkeypatch.setattr(db, "DB_NAME", str(legacy_db))
        db.init_db()
        policy = db.load_all_policies().iloc[0]

        assert policy["title"] == "נוהל קיים"
        assert policy["uploaded_date"] == "01/01/2020 10:00"
        assert pd.isna(policy["updated_date"])

    def test_action_plan_save_and_load(self):
        """בדיקת שמירת תוכנית פעולה וטעינתה"""
        entry_id = db.save_action_plan(
            "פיתוח", "עלייה בדחיפות", "בדיקת עומסים", "2026-12-01"
        )
        plans = db.load_all_action_plans()

        assert len(plans) == 1
        assert plans.iloc[0]["id"] == entry_id
        assert plans.iloc[0]["due_date"] == "2026-12-01"

    def test_update_action_plan_status(self):
        plan_id = db.save_action_plan(
            "פיתוח", "בדיקת עומסים", "בחינת חלוקת משימות", "2026-12-01"
        )

        assert db.update_action_plan_status(plan_id, "בטיפול")
        plans = db.load_all_action_plans()
        assert plans.iloc[0]["id"] == plan_id
        assert plans.iloc[0]["status"] == "בטיפול"

        assert not db.update_action_plan_status(plan_id + 100, "הושלמה")
        assert db.load_all_action_plans().iloc[0]["status"] == "בטיפול"


class TestGeminiTools:

    @pytest.fixture(autouse=True)
    def setup_temp_db(self, tmp_path, monkeypatch):
        monkeypatch.setattr(db, "DB_NAME", str(tmp_path / "tools_test.db"))
        db.init_db()

    @staticmethod
    def _save_report(
        department,
        urgency,
        sentiment=3,
        report_date="01/11/2026 10:00",
        summary=None,
    ):
        db.save_to_db({
            "תאריך": report_date,
            "שם": "עובד לבדיקה",
            "מספר אישי": "12345",
            "מחלקה": department,
            "קטגוריה": "רווחה",
            "דחיפות": urgency,
            "רמת דיוק": 90,
            "תקציר": summary or f"תקציר {department}",
            "המלצה": "בדיקה",
            "טקסט_מקור": f"משוב פתוח של {department}",
            "sentiment": sentiment,
        })

    def test_detect_organizational_anomalies_reports_gap_and_unavailable_metrics(self):
        self._save_report("א", 1)
        self._save_report("ב", 1)
        self._save_report("ג", 10)

        result = json.loads(
            ai_tools.detect_organizational_anomalies.invoke({"threshold": 1})
        )

        urgency_anomalies = [
            item for item in result["anomalies"] if item["metric_key"] == "urgency"
        ]
        assert urgency_anomalies[0]["department"] == "ג"
        assert urgency_anomalies[0]["difference_percent"] == 900.0
        assert "שעות נוספות" in result["unavailable_metrics"]
        assert "ימי מחלה/היעדרות" in result["unavailable_metrics"]

    def test_detect_organizational_anomalies_weights_recent_reports_more(self):
        recent_date = datetime.now().strftime("%d/%m/%Y %H:%M")
        old_date = (datetime.now() - timedelta(days=90)).strftime("%d/%m/%Y %H:%M")
        self._save_report("HR", 10, report_date=old_date)
        self._save_report("HR", 0, report_date=recent_date)
        self._save_report("פיתוח", 3, report_date=recent_date)
        self._save_report("שיווק", 3, report_date=recent_date)

        result = json.loads(
            ai_tools.detect_organizational_anomalies.invoke({"threshold": 1.1})
        )
        hr_urgency = next(
            item
            for item in result["anomalies"]
            if item["department"] == "HR" and item["metric_key"] == "urgency"
        )

        assert hr_urgency["department_average"] == pytest.approx(3.34, abs=0.02)
        assert result["recency_half_life_days"] == 90

    def test_investigate_department_root_cause_uses_department_open_feedback(self):
        self._save_report(
            "פיתוח",
            7,
            summary="העובד עובד לבדיקה, מספר עובד 12345, פנה מ-test@example.com",
        )
        self._save_report("פיתוח", 6)
        self._save_report("שיווק", 9)
        closed_id = int(
            db.load_all_reports().query("department == 'פיתוח'").iloc[0]["id"]
        )
        db.update_status_with_note(closed_id, "סגור", "טופל")

        with patch("ai_engine.get_embedding", return_value=[1.0, 0.0]):
            result = json.loads(
                ai_tools.investigate_department_root_cause.invoke(
                    {"department": "פיתוח", "query": "עומס"}
                )
            )

        assert len(result["feedback"]) == 1
        assert result["department"] == "פיתוח"
        assert "12345" not in json.dumps(result, ensure_ascii=False)
        assert "עובד לבדיקה" not in json.dumps(result, ensure_ascii=False)
        assert "test@example.com" not in json.dumps(result, ensure_ascii=False)

    def test_investigate_department_root_cause_filters_unrelated_feedback_and_departments(
        self,
    ):
        self._save_report("HR", 7, summary="שחיקה ועומס מתמשך")
        self._save_report("HR", 5, summary="תקלה תפעולית במדפסת")
        self._save_report("תפעול", 8, summary="שחיקה ועומס מתמשך")

        def fake_embedding(text, task_type="RETRIEVAL_DOCUMENT"):
            return [0.0, 1.0] if "מדפסת" in text else [1.0, 0.0]

        with patch("ai_engine.get_embedding", side_effect=fake_embedding):
            result = json.loads(
                ai_tools.investigate_department_root_cause.invoke(
                    {"department": "HR", "query": "שחיקה"}
                )
            )

        assert len(result["feedback"]) == 1
        assert "שחיקה" in result["feedback"][0]["summary"]
        assert result["feedback"][0]["similarity"] >= 0.35
    def test_generate_comparison_chart_stores_plotly_figure(self, monkeypatch):
        self._save_report("פיתוח", 8, report_date="01/10/2026 10:00")
        self._save_report("שיווק", 4, report_date="01/11/2026 10:00")
        session_state = {}
        monkeypatch.setattr(ai_tools.st, "session_state", session_state)

        result = json.loads(
            ai_tools.generate_comparison_chart.invoke(
                {"metric": "urgency", "comparison": "over_time"}
            )
        )

        assert result["success"] is True
        assert json.loads(result["figure_json"])["data"]
        assert session_state["generated_comparison_chart"].to_dict()["data"]

    def test_log_action_plan_entry_persists_and_validates_due_date(self):
        result = json.loads(
            ai_tools.log_action_plan.invoke(
                {
                    "department": "פיתוח",
                    "summary": "עומס חריג",
                    "action_item": "בחינת חלוקת משימות",
                    "due_date": "2026-12-01",
                }
            )
        )

        assert result["success"] is True
        assert db.load_all_action_plans().iloc[0]["action_item"] == "בחינת חלוקת משימות"
        with pytest.raises(ValueError, match="ISO date"):
            ai_tools.log_action_plan.invoke(
                {
                    "department": "פיתוח",
                    "summary": "סיכום",
                    "action_item": "פעולה",
                    "due_date": "01/12/2026",
                }
            )

    def test_sql_tool_binds_parameters_and_blocks_writes_and_sensitive_columns(self):
        self._save_report("פיתוח", 8)

        result = json.loads(
            ai_tools.run_sql_query.invoke(
                {
                    "query": "SELECT department, urgency FROM reports WHERE urgency = ?",
                    "parameters": [8],
                }
            )
        )
        assert result["rows"] == [{"department": "פיתוח", "urgency": 8}]

        with pytest.raises(ValueError):
            ai_tools.run_sql_query.invoke({"query": "DELETE FROM reports"})
        with pytest.raises(ValueError):
            ai_tools.run_sql_query.invoke(
                {"query": "WITH sample AS (SELECT 1) DELETE FROM reports"}
            )
        with pytest.raises(ValueError):
            ai_tools.run_sql_query.invoke(
                {"query": "SELECT personal_id FROM reports"}
            )
        with pytest.raises(ValueError):
            ai_tools.run_sql_query.invoke({"query": "SELECT summary FROM reports"})
        with pytest.raises(ValueError):
            ai_tools.run_sql_query.invoke(
                {"query": "SELECT 1; DELETE FROM reports"}
            )

    def test_pandas_tool_aggregates_without_returning_report_text(self):
        self._save_report("פיתוח", 8)
        self._save_report("פיתוח", 4)
        self._save_report("שיווק", 6)

        result = json.loads(
            ai_tools.run_pandas_analysis.invoke(
                {
                    "group_by": "department",
                    "metric": "urgency",
                    "aggregation": "mean",
                }
            )
        )
        assert {
            item["department"]: item["mean_urgency"] for item in result["groups"]
        } == {
            "פיתוח": 6.0,
            "שיווק": 6.0,
        }
        assert "12345" not in json.dumps(result, ensure_ascii=False)

    def test_telegram_tool_rejects_nonurgent_and_reports_delivery_failure(self, monkeypatch):
        with pytest.raises(ValueError, match="8 and above"):
            ai_tools.send_telegram_alert.invoke(
                {"urgency": 7, "department": "פיתוח", "summary": "עומס"}
            )

        monkeypatch.setattr(utils, "TELEGRAM_TOKEN", "token")
        monkeypatch.setattr(utils, "TELEGRAM_CHAT_ID", "chat")
        with patch("utils.send_telegram_alert", return_value=False):
            result = json.loads(
                ai_tools.send_telegram_alert.invoke(
                    {"urgency": 8, "department": "פיתוח", "summary": "עומס"}
                )
            )
        assert result["success"] is False


# ============================================================
# 4. בדיקות מחולל ה-PDF והתמיכה בעברית (pdf_utils.py)
# ============================================================

class TestPDFUtils:

    def test_fix_hebrew_reshaping(self):
        """בדיקת הפיכת כיווניות טקסט בעברית לצורך תצוגה נכונה ב-PDF"""
        raw_text = "שלום"
        reshaped = pdf_utils.fix_hebrew(raw_text)
        assert reshaped != ""
        assert pdf_utils.fix_hebrew("") == ""

    def test_generate_pdf_summary_creation(self):
        """בדיקת יצירת קובץ PDF סיכומי בפועל והחזרת נתיב זמני תקין"""
        df_data = pd.DataFrame([{
            'id': 1,
            'date': '01/10/2026',
            'urgency': 9,
            'sentiment': 2,
            'name': 'ישראל ישראלי',
            'summary': 'דוח בדיקה ל-PDF'
        }])

        pdf_file_path = pdf_utils.generate_pdf_summary(df_data)

        assert pdf_file_path is not None
        assert os.path.exists(pdf_file_path)
        assert os.path.getsize(pdf_file_path) > 0

        # ניקוי הקובץ הזמני
        if os.path.exists(pdf_file_path):
            os.remove(pdf_file_path)


# ============================================================
# 5. בדיקות רכיב הניתוח הוויזואלי (charts_utils.py)
# ============================================================

class TestChartsUtils:

    def test_display_visual_analysis_empty_and_full(self):
        """בדיקת הרצת פונקציות הגרפים מול DataFrame ריק ומלא מול Streamlit ב-Mock"""
        with patch("streamlit.header"), \
             patch("streamlit.info") as mock_info, \
             patch("streamlit.metric"), \
             patch("streamlit.plotly_chart"):

            # הרצה על DataFrame ריק
            charts_utils.display_visual_analysis(pd.DataFrame())
            mock_info.assert_called_once_with("אין מספיק נתונים במערכת להצגת גרפים.")

            # הרצה על DataFrame מלא
            full_df = pd.DataFrame([{
                'id': 1, 'urgency': 9, 'sentiment': 4,
                'category': 'פיננסי', 'status': 'חדש', 'name': 'ישראל'
            }])
            # בדיקה שלא נזרקת שגיאה בעת יצירת גרפי Plotly
            charts_utils.display_visual_analysis(full_df)