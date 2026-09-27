# import streamlit as st

# def apply_custom_style():
#     """מזריק CSS מותאם אישית: עיצוב נקי, מרכוז מלא, ופלטת צבעים ארגונית-הייטקיסטית"""
#     custom_css = """
#     <style>
#         @import url('https://fonts.googleapis.com/css2?family=Assistant:wght@300;400;700&display=swap');
        
#         /* הגדרות בסיס */
#         .stApp {
#             background-color: #f4f6f9;
#         }

#         html, body, [data-testid="stAppViewContainer"] {
#             font-family: 'Assistant', sans-serif !important;
#             direction: rtl;
#             text-align: center !important;
#         }

#         /* --- עיצוב כרטיסי מדדים (Metrics) --- */
#         [data-testid="stMetric"] {
#             background-color: #ffffff !important;
#             border: 1px solid #dcdfe6 !important;
#             border-radius: 16px !important;
#             padding: 22px !important;
#             box-shadow: 0 4px 12px rgba(0,0,0,0.03) !important;
#             display: flex !important;
#             flex-direction: column !important;
#             align-items: center !important;
#             justify-content: center !important;
#             transition: all 0.3s ease;
#         }

#         [data-testid="stMetric"] > div {
#             display: flex !important;
#             flex-direction: column !important;
#             align-items: center !important;
#         }

#         [data-testid="stMetricLabel"] {
#             order: 1 !important;
#             font-size: 1.1rem !important;
#             color: #606266 !important;
#             margin-bottom: 10px !important;
#             font-weight: 400 !important;
#             width: 100% !important;
#             text-align: center !important;
#         }

#         [data-testid="stMetricValue"] {
#             order: 2 !important;
#             font-size: 2.6rem !important;
#             font-weight: 700 !important;
#             color: #1f2937 !important;
#             line-height: 1 !important;
#         }

#         [data-testid="stMetricDelta"] {
#             order: 3 !important;
#             position: absolute !important;
#             bottom: 8px !important;
#         }

#         [data-testid="stMetric"]:hover {
#             transform: translateY(-4px);
#             box-shadow: 0 10px 20px rgba(0,0,0,0.06) !important;
#             border-color: #3b82f6 !important;
#         }

#         /* --- מרכוז כותרות וטקסט --- */
#         .main h1, .main h2, .main h3, 
#         [data-testid="stHeaderBlock"],
#         [data-testid="stMarkdownContainer"] h1, 
#         [data-testid="stMarkdownContainer"] h2, 
#         [data-testid="stMarkdownContainer"] h3 {
#             text-align: center !important;
#             justify-content: center !important;
#             display: flex !important;
#             width: 100% !important;
#         }

#         /* --- עיצוב תיבות נפתחות (Expanders) --- */
#         [data-testid="stExpander"] {
#             background-color: #ffffff !important;
#             border-radius: 12px !important;
#             border: 1px solid #dcdfe6 !important;
#             box-shadow: 0 4px 10px rgba(0,0,0,0.02) !important;
#             margin-bottom: 1rem !important;
#         }
        
#         [data-testid="stExpander"] summary {
#             background-color: #ffffff !important;
#             border-radius: 12px !important;
#             padding: 10px !important;
#         }

#         /* --- עיצוב טופס (Form) --- */
#         [data-testid="stForm"] {
#             background-color: #ffffff !important;
#             border-radius: 16px !important;
#             padding: 30px !important;
#             box-shadow: 0 8px 20px rgba(0,0,0,0.04) !important;
#             border: 1px solid #dcdfe6 !important;
#         }

#         /* --- באנר עליון (Header) --- */
#         .main-header {
#             background: linear-gradient(135deg, #1e3a8a 0%, #3b82f6 100%);
#             padding: 1.8rem;
#             border-radius: 14px;
#             margin-bottom: 2.5rem;
#             color: #ffffff; 
#             box-shadow: 0 8px 20px rgba(30, 58, 138, 0.2);
#             display: flex !important;
#             flex-direction: column !important;
#             align-items: center !important;
#             justify-content: center !important;
#         }

#         /* --- עיצוב סיידבר (Sidebar) --- */
#         [data-testid="stSidebar"] {
#             background-color: #eef2f7 !important;
#             border-left: 2px solid #cbd5e1;
#         }

#         [data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] > label {
#             background-color: #ffffff !important;
#             border: 1px solid #cbd5e1 !important;
#             border-radius: 10px !important;
#             padding: 12px 20px !important;
#             margin-bottom: 8px !important;
#             display: flex !important;
#             flex-direction: column !important;
#             justify-content: center !important;
#             align-items: center !important;
#             width: 100% !important;
#             cursor: pointer;
#         }

#         [data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] > label:has(input:checked) {
#             background-color: #1e3a8a !important;
#             color: white !important;
#             border-color: #1e3a8a !important;
#         }

#         [data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] > label > div:first-child {
#             display: none !important;
#         }

#         /* --- פוטר (Footer) --- */
#         .custom-footer {
#             position: fixed;
#             left: 0; bottom: 0; width: 100%;
#             background-color: rgba(244, 246, 249, 0.95);
#             color: #64748b;
#             text-align: center;
#             padding: 12px 0;
#             z-index: 1000;
#             border-top: 1px solid #cbd5e1;
#             font-size: 0.9rem;
#         }

#         .main .block-container { padding-bottom: 100px !important; }
#         #MainMenu, footer, header {visibility: hidden;}
#     </style>
#     """
#     st.markdown(custom_css, unsafe_allow_html=True)
#     st.markdown('<div class="custom-footer">TeamCare AI – מערכת ניהול רווחה וקבלת החלטות ארגונית © 2026</div>', unsafe_allow_html=True)

# def display_header():
#     """מציג באנר כותרת מעוצב וממורכז"""
#     st.markdown(
#         f"""
#         <div class="main-header">
#             <img src="https://img.icons8.com/fluency/96/group.png" width="75" style="margin-bottom:12px;">
#             <h1 style="color:#ffffff !important; margin:0 !important; font-size: 2.4rem; text-align:center !important; font-weight:700;">TeamCare AI</h1>
#             <p style="color:#bfdbfe !important; margin:5px 0 0 0 !important; font-size: 1.2rem; text-align:center !important; opacity:0.95;">מערכת ניהול רווחה, משוב עובדים וקבלת החלטות ארגונית</p>
#         </div>
#         """, 
#         unsafe_allow_html=True
#     )








import streamlit as st

def apply_custom_style():
    """מזריק CSS ברמת פרימיום Light Mode: רקע נקי, רשת הייטק עדינה, כרטיסי זכוכית וצלליות רכות"""
    custom_css = """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Assistant:wght@300;400;500;600;700;800&display=swap');
        
        /* --- רקע בהיר מודרני עם רשת הייטק עדינה וכתמי תאורה רכים --- */
        .stApp {
            background-color: #f8fafc;
            background-image: 
                radial-gradient(at 0% 0%, rgba(59, 130, 246, 0.08) 0px, transparent 50%),
                radial-gradient(at 100% 100%, rgba(30, 58, 138, 0.06) 0px, transparent 50%),
                linear-gradient(to right, rgba(226, 232, 240, 0.6) 1px, transparent 1px),
                linear-gradient(to bottom, rgba(226, 232, 240, 0.6) 1px, transparent 1px);
            background-size: 100% 100%, 100% 100%, 36px 36px, 36px 36px;
            background-attachment: fixed;
        }

        html, body, [data-testid="stAppViewContainer"] {
            font-family: 'Assistant', sans-serif !important;
            direction: rtl;
            text-align: center !important;
            color: #0f172a;
        }

        /* --- סרגלי גלילה מעוצבים --- */
        ::-webkit-scrollbar {
            width: 6px;
            height: 6px;
        }
        ::-webkit-scrollbar-track {
            background: #f1f5f9;
        }
        ::-webkit-scrollbar-thumb {
            background: #cbd5e1;
            border-radius: 4px;
        }
        ::-webkit-scrollbar-thumb:hover {
            background: #94a3b8;
        }

        /* --- אנימציית הופעה חלקה --- */
        @keyframes eliteFadeIn {
            from { opacity: 0; transform: translateY(12px); }
            to { opacity: 1; transform: translateY(0); }
        }
        
        .main .block-container > div {
            animation: eliteFadeIn 0.35s cubic-bezier(0.16, 1, 0.3, 1) forwards;
        }

        /* --- כרטיסי מדדים (Metrics) באפקט זכוכית בהירה ויוקרתית --- */
        [data-testid="stMetric"] {
            background: rgba(255, 255, 255, 0.85) !important;
            backdrop-filter: blur(16px);
            -webkit-backdrop-filter: blur(16px);
            border: 1px solid rgba(226, 232, 240, 0.9) !important;
            border-radius: 20px !important;
            padding: 24px !important;
            box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.04), 0 8px 10px -6px rgba(0, 0, 0, 0.02) !important;
            display: flex !important;
            flex-direction: column !important;
            align-items: center !important;
            justify-content: center !important;
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        }

        [data-testid="stMetric"] > div {
            display: flex !important;
            flex-direction: column !important;
            align-items: center !important;
        }

        [data-testid="stMetricLabel"] {
            order: 1 !important;
            font-size: 1rem !important;
            color: #64748b !important;
            margin-bottom: 6px !important;
            font-weight: 600 !important;
            width: 100% !important;
            text-align: center !important;
        }

        [data-testid="stMetricValue"] {
            order: 2 !important;
            font-size: 2.6rem !important;
            font-weight: 800 !important;
            background: linear-gradient(135deg, #1e3a8a 0%, #2563eb 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            line-height: 1.1 !important;
        }

        [data-testid="stMetricDelta"] {
            order: 3 !important;
            position: absolute !important;
            bottom: 10px !important;
        }

        [data-testid="stMetric"]:hover {
            transform: translateY(-4px);
            border-color: #3b82f6 !important;
            box-shadow: 0 20px 35px -10px rgba(37, 99, 235, 0.12) !important;
        }

        /* --- מרכוז כותרות וטקסטים --- */
        .main h1, .main h2, .main h3, 
        [data-testid="stHeaderBlock"],
        [data-testid="stMarkdownContainer"] h1, 
        [data-testid="stMarkdownContainer"] h2, 
        [data-testid="stMarkdownContainer"] h3 {
            text-align: center !important;
            justify-content: center !important;
            display: flex !important;
            width: 100% !important;
            color: #0f172a !important;
            font-weight: 700;
        }

        /* --- לשוניות (Tabs) בעיצוב נקי ומרחף --- */
        [data-baseweb="tab-list"] {
            gap: 8px;
            background-color: rgba(241, 245, 249, 0.9);
            backdrop-filter: blur(12px);
            padding: 6px;
            border-radius: 16px;
            border: 1px solid rgba(226, 232, 240, 0.8);
            justify-content: center;
        }

        [data-baseweb="tab"] {
            border-radius: 12px !important;
            font-weight: 600 !important;
            color: #64748b !important;
            padding: 10px 20px !important;
            transition: all 0.2s ease;
        }

        [data-baseweb="tab"]:hover {
            color: #0f172a !important;
            background-color: rgba(255, 255, 255, 0.8);
        }

        [aria-selected="true"] {
            background: linear-gradient(135deg, #1e3a8a 0%, #2563eb 100%) !important;
            color: #ffffff !important;
            box-shadow: 0 4px 15px rgba(37, 99, 235, 0.3);
        }

        /* --- תיבות נפתחות (Expanders) יוקרתיות --- */
        [data-testid="stExpander"] {
            background-color: rgba(255, 255, 255, 0.85) !important;
            backdrop-filter: blur(12px);
            border-radius: 16px !important;
            border: 1px solid rgba(226, 232, 240, 0.9) !important;
            box-shadow: 0 4px 15px rgba(0, 0, 0, 0.02) !important;
            margin-bottom: 1.2rem !important;
            transition: all 0.2s ease;
        }
        
        [data-testid="stExpander"]:hover {
            border-color: #3b82f6 !important;
            box-shadow: 0 8px 25px rgba(59, 130, 246, 0.08) !important;
        }
        
        [data-testid="stExpander"] summary {
            background-color: transparent !important;
            border-radius: 16px !important;
            padding: 14px 18px !important;
            font-weight: 600;
            color: #0f172a;
        }

        /* --- טפסים (Forms) באפקט זכוכית תלת ממדי --- */
        [data-testid="stForm"] {
            background: rgba(255, 255, 255, 0.9) !important;
            backdrop-filter: blur(16px);
            -webkit-backdrop-filter: blur(16px);
            border-radius: 24px !important;
            padding: 40px !important;
            box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.06), 0 0 0 1px rgba(226, 232, 240, 0.8) !important;
        }

        /* --- שדות קלט (Inputs & TextAreas) נקיים --- */
        input, textarea, select {
            background-color: #ffffff !important;
            color: #0f172a !important;
            border-radius: 12px !important;
            border: 1px solid #cbd5e1 !important;
            padding: 12px !important;
            transition: all 0.2s ease !important;
        }
        
        input:focus, textarea:focus {
            border-color: #3b82f6 !important;
            box-shadow: 0 0 0 4px rgba(59, 130, 246, 0.15) !important;
            background-color: #ffffff !important;
        }

        /* --- באנר עליון (Header) וואו-פקטור אמיתי ב-Light Mode --- */
        .main-header {
            background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 50%, #2563eb 100%);
            padding: 3.5rem 2rem;
            border-radius: 24px;
            margin-bottom: 2.5rem;
            color: #ffffff; 
            box-shadow: 0 20px 40px -10px rgba(37, 99, 235, 0.3);
            display: flex !important;
            flex-direction: column !important;
            align-items: center !important;
            justify-content: center !important;
            position: relative;
            overflow: hidden;
        }
        
        .main-header::before {
            content: '';
            position: absolute;
            top: 0; left: 0; right: 0; bottom: 0;
            background-image: 
                radial-gradient(circle at 15% 20%, rgba(255, 255, 255, 0.15) 0%, transparent 45%),
                radial-gradient(circle at 85% 80%, rgba(59, 130, 246, 0.3) 0%, transparent 55%),
                linear-gradient(to right, rgba(255,255,255,0.04) 1px, transparent 1px),
                linear-gradient(to bottom, rgba(255,255,255,0.04) 1px, transparent 1px);
            background-size: 100% 100%, 100% 100%, 28px 28px, 28px 28px;
            pointer-events: none;
        }

        /* --- תפריט צד (Sidebar) מעוצב כפלטפורמת SaaS בהירה --- */
        [data-testid="stSidebar"] {
            background-color: rgba(248, 250, 252, 0.95) !important;
            backdrop-filter: blur(12px);
            border-left: 1px solid rgba(226, 232, 240, 0.9);
        }

        [data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] > label {
            background-color: #ffffff !important;
            border: 1px solid rgba(226, 232, 240, 0.9) !important;
            border-radius: 14px !important;
            padding: 16px 20px !important;
            margin-bottom: 12px !important;
            display: flex !important;
            flex-direction: column !important;
            justify-content: center !important;
            align-items: center !important;
            width: 100% !important;
            cursor: pointer;
            box-shadow: 0 2px 6px rgba(0,0,0,0.02);
            transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
            color: #334155;
        }

        [data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] > label:hover {
            border-color: #3b82f6 !important;
            background-color: #f8fafc !important;
            color: #0f172a !important;
            transform: translateY(-2px);
            box-shadow: 0 6px 15px rgba(59, 130, 246, 0.1);
        }

        [data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] > label:has(input:checked) {
            background: linear-gradient(135deg, #1e3a8a 0%, #2563eb 100%) !important;
            color: white !important;
            border-color: transparent !important;
            box-shadow: 0 8px 20px -4px rgba(37, 99, 235, 0.35) !important;
            transform: translateY(-2px);
        }

        [data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] > label > div:first-child {
            display: none !important;
        }

        /* --- כפתורים כלליים --- */
        .stButton > button {
            border-radius: 12px !important;
            font-weight: 700 !important;
            background: linear-gradient(135deg, #1e3a8a 0%, #2563eb 100%) !important;
            color: white !important;
            border: none !important;
            padding: 0.6rem 1.5rem !important;
            box-shadow: 0 4px 12px rgba(37, 99, 235, 0.25);
            transition: all 0.2s ease !important;
        }
        
        .stButton > button:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 20px rgba(37, 99, 235, 0.4) !important;
        }

        /* --- פוטר מובנה מושתת זכוכית --- */
        .custom-footer {
            position: fixed;
            left: 0; bottom: 0; width: 100%;
            background-color: rgba(248, 250, 252, 0.9);
            backdrop-filter: blur(12px);
            color: #64748b;
            text-align: center;
            padding: 12px 0;
            z-index: 1000;
            border-top: 1px solid rgba(226, 232, 240, 0.8);
            font-size: 0.85rem;
            font-weight: 500;
        }

        .main .block-container { padding-bottom: 100px !important; }
        #MainMenu, footer, header {visibility: hidden;}
    </style>
    """
    st.markdown(custom_css, unsafe_allow_html=True)
    st.markdown('<div class="custom-footer">TeamCare AI – מערכת ניהול רווחה וקבלת החלטות ארגונית © 2026</div>', unsafe_allow_html=True)

def display_header():
    """מציג באנר כותרת עילית בעיצוב Light Mode מרהיב"""
    st.markdown(
        f"""
        <div class="main-header">
            <img src="https://img.icons8.com/fluency/96/group.png" width="86" style="margin-bottom:14px; filter: drop-shadow(0 8px 16px rgba(0,0,0,0.25)); position: relative; z-index: 2;">
            <h1 style="color:#ffffff !important; margin:0 !important; font-size: 3rem; text-align:center !important; font-weight:800; letter-spacing: -0.03em; position: relative; z-index: 2;">TeamCare AI</h1>
            <p style="color:#bfdbfe !important; margin:10px 0 0 0 !important; font-size: 1.25rem; text-align:center !important; opacity:0.95; font-weight: 300; position: relative; z-index: 2;">מערכת ניהול רווחה, משוב עובדים וקבלת החלטות ארגונית חכמה</p>
        </div>
        """, 
        unsafe_allow_html=True
    )