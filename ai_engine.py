import google.generativeai as genai
import os
import json
import re
import time
from dotenv import load_dotenv

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

def validate_ai_response(data):
    """מוודא שתשובת ה-AI עומדת בכללים העסקיים והטווחים המותרים"""
    if not isinstance(data, dict):
        return None
        
    # בדיקת שדות חובה
    required_fields = ["category", "urgency", "confidence", "summary", "action_item", "sentiment"]
    for field in required_fields:
        if field not in data:
            return None
            
    # בדיקת קטגוריות מותרות
    valid_categories = ["Financial", "Career", "Family", "Mental", "Logistics", "Medical"]
    if data.get("category") not in valid_categories:
        return None
        
    # בדיקת טווחים מספרים וטיפוסים
    urgency = data.get("urgency")
    if not isinstance(urgency, int) or not (1 <= urgency <= 10):
        return None
        
    confidence = data.get("confidence")
    if not isinstance(confidence, int) or not (0 <= confidence <= 100):
        return None
        
    sentiment = data.get("sentiment")
    if not isinstance(sentiment, int) or not (1 <= sentiment <= 5):
        return None
        
    # בדיקה ששדות הטקסט אינם ריקים
    if not str(data.get("summary", "")).strip() or not str(data.get("action_item", "")).strip():
        return None
        
    return data

def analyze_report(user_text, max_retries=3):
    """מנתח את הפנייה באמצעות ה-AI עם מנגנון נסיונות חוזרים (Retry) והתאוששות מושכלת לפי סוג השגיאה"""
    model_names = ['gemini-flash-lite-latest']
    
    for name in model_names:
        for attempt in range(max_retries):
            try:
                model = genai.GenerativeModel(name)
                prompt = f"""Analyze this employee report/feedback: "{user_text}". 
                Return ONLY JSON:
                {{
                    "category": "Financial/Career/Family/Mental/Logistics/Medical", 
                    "urgency": 1-10, 
                    "confidence": 0-100,
                    "summary": "Hebrew summary", 
                    "action_item": "Hebrew recommendation",
                    "sentiment": 1-5
                }}"""
                
                response = model.generate_content(prompt)
                clean_json = re.sub(r'```json|```', '', response.text).strip()
                
                parsed_data = json.loads(clean_json)
                
                # הפעלת שכבת הוולידציה העסקית
                validated_data = validate_ai_response(parsed_data)
                
                if validated_data is not None:
                    return validated_data  # הצלחנו לקבל פלט תקין לחלוטין!
                
            except Exception as e:
                error_str = str(e)
                
                # 1. טיפול בשגיאת 429 / Rate Limit (המתנה הדרגתית וניסיון חוזר עד המכסה)
                if "429" in error_str or "ResourceExhausted" in error_str:
                    if attempt < max_retries - 1:
                        time.sleep(2 * (attempt + 1))  # Exponential Backoff
                        continue
                    else:
                        break  # מוצו הניסיונות
                
                # 2. טיפול ב-JSON לא תקין או שגיאת תקשורת זמנית -> ניסיון חוזר
                if isinstance(e, json.JSONDecodeError) or "connection" in error_str.lower():
                    if attempt < max_retries - 1:
                        continue
                
                # עבור שגיאות אחרות בניסיון האחרון נצא מהלולאה ונחזיר None
                if attempt == max_retries - 1:
                    break
                    
    return None

def retrieve_relevant_policies(question, policies_df):
    """מנגנון RAG בסיסי לשליפת סעיפי מדיניות רלוונטיים מתוך מסמכי החברה בהתאם לשאלה"""
    if policies_df.empty:
        return "אין עדיין מסמכי מדיניות או נהלים שהועלו למערכת."
    
    # חיפוש מילות מפתח פשוט ויעיל או מחזור כלל הנהלים אם השאלה כללית
    relevant_texts = []
    q_words = set(question.lower().split())
    
    for _, row in policies_df.iterrows():
        content = row['content']
        title = row['title']
        # בדיקת התאמה לפי מילות מפתח או הבאת הכל אם המאגר קטן
        score = sum(1 for word in q_words if word in content.lower())
        relevant_texts.append((score, f"--- נוהל: {title} ---\n{content}"))
    
    # מיון לפי רלוונטיות והחזרת המקטעים המובילים
    relevant_texts.sort(key=lambda x: x[0], reverse=True)
    top_policies = [item[1] for item in relevant_texts[:3]]  
    
    return "\n\n".join(top_policies)

def create_chat_session_with_rag(reports_df, policies_df):
    """יוצר סשן צ'אט אינטראקטיבי המשלב גם נתוני פניות וגם נהלי חברה (RAG)"""
    try:
        cols_to_drop = ['history', 'file_path', 'personal_id']
        available_cols = [c for c in cols_to_drop if c in reports_df.columns]
        data_summary = reports_df.drop(columns=available_cols).to_string()
        
        # איסוף ראשוני של כלל הנהלים כהקשר מערכתי
        policies_summary = "\n".join([f"שם מסמך: {r['title']}\nתוכן: {r['content']}" for _, r in policies_df.iterrows()]) if not policies_df.empty else "אין מסמכים"

        model = genai.GenerativeModel('gemini-flash-lite-latest')
        chat = model.start_chat(history=[])
        
        initial_context = f"""You are an enterprise HR advisor and executive analytics assistant with access to company policies and employee reports.
        
        COMPANY POLICIES & GUIDELINES (RAG Base):
        {policies_summary}
        
        EMPLOYEE REPORTS DATA:
        {data_summary}
        
        Answer the manager's questions in Hebrew clearly, professionally, and concisely, leveraging both the company policies and employee report data when applicable."""
        
        chat.send_message(initial_context)
        return chat
    except Exception as e:
        return None