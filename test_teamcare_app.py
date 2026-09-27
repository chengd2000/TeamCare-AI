import pytest
from unittest.mock import MagicMock, patch
import pandas as pd

with patch("streamlit.set_page_config"), patch("streamlit.sidebar"), patch("style_utils.apply_custom_style"):
    import ai_engine
    import database as db
    import utils

@pytest.fixture
def mock_gemini_response():
    return {
        "category": "Financial",
        "urgency": 9,
        "confidence": 95,
        "summary": "העובד מדווח על בעיה פיננסית דחופה",
        "action_item": "להפנות לרווחה או מחלקת שכר",
        "sentiment": 1
    }

def test_ai_analysis_logic(mock_gemini_response):
    with patch("google.generativeai.GenerativeModel") as mock_model:
        mock_instance = mock_model.return_value
        mock_instance.generate_content.return_value.text = str(mock_gemini_response).replace("'", '"')
        
        result = ai_engine.analyze_report("יש לי בעיות שכר חמורות החודש")
        
        assert result["category"] == "Financial"
        assert result["urgency"] >= 8
        assert "פיננסית" in result["summary"]

def test_database_init():
    with patch("sqlite3.connect") as mock_connect:
        db.init_db()
        mock_connect.return_value.cursor.return_value.execute.assert_called()

def test_sentiment_metric_calculation():
    data = {
        'sentiment': [1, 5, 3],
        'urgency': [10, 2, 5],
        'category': ['Financial', 'Medical', 'Financial']
    }
    df = pd.DataFrame(data)
    
    avg_sentiment = df['sentiment'].mean()
    urgent_cases = len(df[df['urgency'] >= 8])
    
    assert avg_sentiment == 3.0
    assert urgent_cases == 1

def test_telegram_payload_format():
    with patch("requests.post") as mock_post:
        from utils import send_telegram_alert
        
        message = "בדיקת התראה ארגונית"
        send_telegram_alert(message)
        
        if mock_post.called:
            args, kwargs = mock_post.call_args
            assert "chat_id" in kwargs["json"]
            assert kwargs["json"]["text"] == message

# --- בדיקות חדשות נוספות ---

def test_employee_id_validation():
    # בדיקת תקינות מספר עובד (5-8 ספרות)
    assert utils.is_valid_employee_id("12345") == True
    assert utils.is_valid_employee_id("12345678") == True
    assert utils.is_valid_employee_id("1234") == False       # קצר מדי
    assert utils.is_valid_employee_id("123456789") == False  # ארוך מדי
    assert utils.is_valid_employee_id("abcde") == False      # אותיות במקום ספרות

def test_database_save():
    with patch("sqlite3.connect") as mock_connect:
        mock_cursor = mock_connect.return_value.cursor.return_value
        entry = {
            "תאריך": "27/09/2026 12:00",
            "שם": "ישראל ישראלי",
            "מספר אישי": "12345",
            "מחלקה": "פיתוח (R&D)",
            "קטגוריה": "פיננסי",
            "דחיפות": 8,
            "רמת דיוק": 90,
            "תקציר": "בעיית שכר",
            "המלצה": "בדיקה מול שכר",
            "טקסט_מקור": "יש לי בעיית שכר",
            "sentiment": 2,
            "file_path": None
        }
        db.save_to_db(entry)
        mock_cursor.execute.assert_called()
        mock_connect.return_value.commit.assert_called()

def test_ai_chat_session_creation():
    with patch("google.generativeai.GenerativeModel") as mock_model:
        df_test = pd.DataFrame({
            'id': [1],
            'name': ['ישראל'],
            'department': ['פיתוח (R&D)'],
            'summary': ['בעיית שכר'],
            'urgency': [8],
            'status': ['חדש']
        })
        session = ai_engine.create_chat_session(df_test)
        assert session is not None