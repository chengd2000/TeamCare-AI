import google.generativeai as genai
import os
import json
import re
from dotenv import load_dotenv

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

def analyze_report(user_text):
    model_names = ['gemini-flash-lite-latest']
    for name in model_names:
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
            return json.loads(clean_json)
        except Exception as e:
            if "429" in str(e):
                continue
            raise e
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