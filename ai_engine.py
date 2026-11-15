import google.generativeai as genai
import os
import json
import re
import time
import numpy as np
import faiss
import pandas as pd
from dotenv import load_dotenv
import database as db

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

EMBEDDING_MODEL = "models/text-embedding-004"
GENERATION_MODEL = 'gemini-flash-lite-latest'

def get_safe_response_text(response):
    """חילוץ בטוח של הטקסט מתשובת ה-AI גם אם היא מורכבת מכמה חלקים (Parts)"""
    try:
        return response.text
    except Exception:
        try:
            if hasattr(response, 'parts') and response.parts:
                return "".join([p.text for p in response.parts if hasattr(p, 'text')])
            elif hasattr(response, 'candidates') and response.candidates:
                parts = response.candidates[0].content.parts
                return "".join([p.text for p in parts if hasattr(p, 'text')])
        except Exception:
            pass
        return str(response)

def validate_ai_response(data):
    """מוודא שתשובת ה-AI עומדת בכללים העסקיים והטווחים המותרים"""
    if not isinstance(data, dict):
        return None
        
    required_fields = ["category", "urgency", "confidence", "summary", "action_item", "sentiment"]
    for field in required_fields:
        if field not in data:
            return None
            
    valid_categories = ["Financial", "Career", "Family", "Mental", "Logistics", "Medical"]
    if data.get("category") not in valid_categories:
        return None
        
    urgency = data.get("urgency")
    if not isinstance(urgency, int) or not (1 <= urgency <= 10):
        return None
        
    confidence = data.get("confidence")
    if not isinstance(confidence, int) or not (0 <= confidence <= 100):
        return None
        
    sentiment = data.get("sentiment")
    if not isinstance(sentiment, int) or not (1 <= sentiment <= 5):
        return None
        
    if not str(data.get("summary", "")).strip() or not str(data.get("action_item", "")).strip():
        return None
        
    return data

def analyze_report(user_text, max_retries=3):
    """מנתח את הפנייה באמצעות ה-AI עם מנגנון נסיונות חוזרים והתאוששות מושכלת"""
    for attempt in range(max_retries):
        try:
            model = genai.GenerativeModel(GENERATION_MODEL)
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
            raw_text = get_safe_response_text(response)
            clean_json = re.sub(r'```json|```', '', raw_text).strip()
            parsed_data = json.loads(clean_json)
            validated_data = validate_ai_response(parsed_data)
            
            if validated_data is not None:
                return validated_data
                
        except Exception as e:
            error_str = str(e)
            if "429" in error_str or "ResourceExhausted" in error_str:
                if attempt < max_retries - 1:
                    time.sleep(2 * (attempt + 1))
                    continue
            if isinstance(e, json.JSONDecodeError) or "connection" in error_str.lower():
                if attempt < max_retries - 1:
                    continue
            if attempt == max_retries - 1:
                break
                
    return None

def get_embedding(text):
    """מפיק וקטור Embedding למקטע טקסט באמצעות מודל ההטמעה של Google"""
    try:
        response = genai.embed_content(
            model=EMBEDDING_MODEL,
            content=text,
            task_type="retrieval_document"
        )
        return response['embedding']
    except Exception as e:
        return None

def build_faiss_index(policies_df):
    """בונה אינדקס FAISS סמנטי אמיתי מתוך מסמכי המדיניות ב-DB עם פיצול טקסט גמיש"""
    if policies_df.empty:
        return None, []
    
    embeddings_list = []
    metadata_list = []
    
    for _, row in policies_df.iterrows():
        title = row.get('title', 'ללא כותרת')
        content = row.get('content', '')
        
        # פיצול חכם וגמיש למקטעים (Chunks) לפי שורות או פסקאות
        chunks = [c.strip() for c in re.split(r'\n\s*\n', content) if len(c.strip()) > 3]
        if not chunks:
            chunks = [content]
            
        for chunk in chunks:
            emb = get_embedding(chunk)
            if emb is not None:
                embeddings_list.append(emb)
                metadata_list.append({"title": title, "content": chunk})
                
    if not embeddings_list:
        return None, []
        
    embeddings_matrix = np.array(embeddings_list).astype('float32')
    dimension = embeddings_matrix.shape[1]
    
    # יצירת אינדקס FAISS מבוסס מרחק אוקלידי (IndexFlatL2)
    index = faiss.IndexFlatL2(dimension)
    index.add(embeddings_matrix)
    
    return index, metadata_list

def semantic_search_policies(query, policies_df=None, top_k=3):
    """
    מבצע חיפוש סמנטי אמיתי (Pure Semantic RAG) באמצעות אמבדינג ו-FAISS, 
    כולל מנגנון גיבוי מושכל למקרה של תקלת תקשורת רגעית מול מודל ההטמעה.
    """
    if policies_df is None or policies_df.empty:
        policies_df = db.load_all_policies()
        
    if policies_df.empty:
        return "אין עדיין מסמכי מדיניות או נהלים שהועלו למערכת.", []
        
    relevant_snippets = []
    sources_used = []
    
    # 1. ניסיון לבנות אינדקס FAISS ולהריץ חיפוש וקטורי סמנטי
    try:
        index, metadata = build_faiss_index(policies_df)
        if index is not None and metadata:
            query_emb = genai.embed_content(
                model=EMBEDDING_MODEL,
                content=query,
                task_type="retrieval_query"
            )['embedding']
            
            query_vector = np.array([query_emb]).astype('float32')
            actual_k = min(top_k, len(metadata))
            distances, indices = index.search(query_vector, actual_k)
            
            for dist, idx in zip(distances[0], indices[0]):
                if idx != -1 and idx < len(metadata):
                    item = metadata[idx]
                    snippet = f"--- נוהל: {item['title']} ---\n{item['content']}"
                    if snippet not in relevant_snippets:
                        relevant_snippets.append(snippet)
                    if item['title'] not in sources_used:
                        sources_used.append(item['title'])
    except Exception:
        pass # במקרה של חריגה רגעית ב-API, ממשיך לגיבוי הטקסטואלי הישיר
        
    # 2. גיבוי בטוח במידה ומסיבה כלשהי החיפוש הווקטורי לא החזיר תוצאות
    if not relevant_snippets:
        for _, row in policies_df.iterrows():
            title = row.get('title', 'ללא כותרת')
            content = row.get('content', '')
            snippet = f"--- נוהל: {title} ---\n{content}"
            if snippet not in relevant_snippets:
                relevant_snippets.append(snippet)
            if title not in sources_used:
                sources_used.append(title)
                
    if not relevant_snippets:
        return "לא נמצאו נהלים רלוונטיים במאגר המידע.", []
        
    return "\n\n".join(relevant_snippets), sources_used

def create_chat_session_with_semantic_rag(reports_df, policies_df=None):
    """יוצר סשן צ'אט מופרד המקבל הקשר מערכתי נקי"""
    try:
        from tools import (
            detect_organizational_anomalies,
            generate_comparison_chart,
            investigate_department_root_cause,
            log_action_plan_entry,
        )

        cols_to_drop = ['history', 'file_path', 'personal_id']
        available_cols = [c for c in cols_to_drop if c in reports_df.columns]
        data_summary = reports_df.drop(columns=available_cols).to_string()

        model = genai.GenerativeModel(
            GENERATION_MODEL,
            tools=[
                detect_organizational_anomalies,
                investigate_department_root_cause,
                generate_comparison_chart,
                log_action_plan_entry,
            ],
        )
        chat = model.start_chat(
            history=[], enable_automatic_function_calling=True
        )
        
        initial_context = f"""You are an enterprise HR advisor and executive analytics assistant.
        You answer management queries regarding employee reports and company policies with high precision.
        Use the available functions when a request requires statistical anomaly analysis,
        department-specific open-feedback investigation, a comparison chart, or recording
        an action plan. Never claim that an action plan or chart was saved unless its tool
        reports success. Explain when a requested organizational metric is unavailable.
        
        EMPLOYEE REPORTS DATA SUMMARY:
        {data_summary}
        
        Always provide clear, professional answers in Hebrew, citing policy sources when retrieved."""
        
        chat.send_message(initial_context)
        return chat
    except Exception as e:
        return None

def send_chat_message_safely(chat_session, prompt_text):
    """שולח הודעה לסשן הצ'אט בצורה בטוחה המונעת שגיאות מרובות חלקים ומחלצת את הטקסט כהלכה"""
    try:
        response = chat_session.send_message(prompt_text)
        return get_safe_response_text(response)
    except Exception as e:
        return f"שגיאה בקבלת מענה מה-AI: {e}"

# --- פונקציות תאימות לאחור (Aliases) עבור app.py ---
def retrieve_relevant_policies(question, policies_df=None):
    snippet, _ = semantic_search_policies(question, policies_df)
    return snippet

create_chat_session_with_semantic_rag = create_chat_session_with_semantic_rag