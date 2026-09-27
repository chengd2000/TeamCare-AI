# import google.generativeai as genai
# import os
# import json
# import re
# from dotenv import load_dotenv

# load_dotenv()
# genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

# def analyze_report(user_text):
#     model_names = ['gemini-flash-lite-latest']
#     for name in model_names:
#         try:
#             model = genai.GenerativeModel(name)
#             prompt = f"""Analyze this employee report/feedback: "{user_text}". 
#             Return ONLY JSON:
#             {{
#                 "category": "Financial/Career/Family/Mental/Logistics/Medical", 
#                 "urgency": 1-10, 
#                 "confidence": 0-100,
#                 "summary": "Hebrew summary", 
#                 "action_item": "Hebrew recommendation",
#                 "sentiment": 1-5
#             }}"""
#             response = model.generate_content(prompt)
#             clean_json = re.sub(r'```json|```', '', response.text).strip()
#             return json.loads(clean_json)
#         except Exception as e:
#             if "429" in str(e):
#                 continue
#             raise e
#     return None

# def answer_manager_question(question, reports_df):
#     try:
#         cols_to_drop = ['history', 'file_path', 'personal_id']
#         available_cols = [c for c in cols_to_drop if c in reports_df.columns]
#         data_summary = reports_df.drop(columns=available_cols).to_string()
        
#         model = genai.GenerativeModel('gemini-flash-lite-latest')
#         prompt = f"""You are an enterprise HR advisor and executive analytics assistant. 
#         Based on the following employee report data, answer the manager's question with precise insights, trends, and recommendations.
        
#         DATA:
#         {data_summary}
        
#         QUESTION: {question}
        
#         Answer in Hebrew clearly, professionally and concisely."""
        
#         response = model.generate_content(prompt)
#         return response.text
#     except Exception as e:
#         return f"שגיאה במנוע ה-AI: {e}"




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

def answer_manager_question(question, reports_df):
    try:
        cols_to_drop = ['history', 'file_path', 'personal_id']
        available_cols = [c for c in cols_to_drop if c in reports_df.columns]
        data_summary = reports_df.drop(columns=available_cols).to_string()
        
        model = genai.GenerativeModel('gemini-flash-lite-latest')
        prompt = f"""You are an enterprise HR advisor and executive analytics assistant. 
        Based on the following employee report data, answer the manager's question with precise insights, trends, and recommendations.
        
        DATA:
        {data_summary}
        
        QUESTION: {question}
        
        Answer in Hebrew clearly, professionally and concisely."""
        
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"שגיאה במנוע ה-AI: {e}"

def create_chat_session(reports_df):
    """יוצר סשן צ'אט אינטראקטיבי עם ה-AI המבוסס על נתוני הפניות"""
    try:
        cols_to_drop = ['history', 'file_path', 'personal_id']
        available_cols = [c for c in cols_to_drop if c in reports_df.columns]
        data_summary = reports_df.drop(columns=available_cols).to_string()
        
        model = genai.GenerativeModel('gemini-flash-lite-latest')
        chat = model.start_chat(history=[])
        
        # הודעת הקשר ראשונית לבוט
        initial_context = f"""You are an enterprise HR advisor and executive analytics assistant. 
        You have access to the following employee report data:
        {data_summary}
        
        Answer the manager's questions in Hebrew clearly, professionally, and concisely, keeping context from previous messages in the conversation."""
        
        chat.send_message(initial_context)
        return chat
    except Exception as e:
        return None