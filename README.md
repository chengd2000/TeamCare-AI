# TeamCare AI 🏢🤖

> An enterprise-grade employee welfare, feedback management, and executive decision-making platform powered by Google Gemini AI, Streamlit, and a LangGraph ReAct agent.

---

## 🌟 Overview

**TeamCare AI** is an intelligent HR and organizational wellbeing platform designed to bridge the gap between employees and management. By leveraging advanced generative AI models and **Semantic RAG (Retrieval-Augmented Generation)** utilizing Google's `gemini-embedding-2` and Meta's **FAISS** vector similarity search, the system automatically analyzes employee feedback, categorizes concerns, calculates urgency scores and sentiment metrics, and provides executives with deep operational insights through interactive dashboards, visual analytics, and a conversational AI assistant grounded in both live reports and dynamically indexed company policies.

---

## ✨ Key Features

- **📝 Smart Employee Portal:** Allows employees to submit feedback or requests across various categories (Financial, Career, Family, Mental Wellbeing, Logistics, Medical) with file attachment support (`PDF`, `PNG`, `JPG`, `JPEG`).
- **🤖 AI-Powered Analysis:** Automatically extracts summaries, actionable recommendations, confidence scores, urgency levels (1-10), and sentiment scores using **Google Gemini**.
- **🛡️ Robust AI Validation & Recovery**: Implements a dedicated validation and retry layer that enforces business rules (whitelist categories, strict numerical ranges, non-empty text fields) and recovers gracefully from malformed LLM outputs.
- **🚨 Automated Alerts:** Sends instant real-time Telegram alerts for high-urgency reports ($\ge 8$).
- **📊 Executive Dashboard (HR View):**
  - Real-time metrics and KPI tracking.
  - Critical issues triage and status tracking (New, In Progress, Closed) with full audit trails (Audit Trail).
  - Advanced filtering and search capabilities (including department filtering).
- **📚 Semantic RAG Company Policies Management:** Allows HR managers to upload, store, and manage official company policies, handbooks, and guidelines directly within the system's vector-indexed knowledge base.
- **💬 AI Chat Assistant (LangGraph ReAct):** A conversational Gemini agent can plan and chain database, Pandas analytics, policy RAG, and operational tools across a session. Streamlit shows tool activity without exposing model chain-of-thought.
- **🧰 Restricted Agent Tools:** Read-only parameterized SQL, approved Pandas aggregates, FAISS policy search and anonymized department-feedback summaries, interactive in-chat Plotly comparisons, dated action plans, and explicitly requested Telegram alerts. Metrics not collected by the application (such as overtime and sick days) are reported as unavailable rather than estimated.
- **📈 Visual Analytics & PDF Reports:** Generates visual Plotly charts and exports fully formatted executive PDF reports with native Hebrew text support and RTL layout consistency.
- **🔒 Security & Auditing:** Secure access control with encrypted admin credentials and comprehensive access logs.

---

## 🛠️ Tech Stack

- **Frontend & UI:** Streamlit (Custom Light Mode, Glassmorphism CSS styling, responsive layout, full RTL support for chat bubbles and lists).
- **AI / LLM & Embeddings:** LangChain `ChatGoogleGenerativeAI` and `GoogleGenerativeAIEmbeddings` (`gemini-flash-lite-latest`, `gemini-embedding-2`).
- **Agent Orchestration & Memory:** LangGraph ReAct loop with per-Streamlit-session chat history.
- **Vector Search:** Meta FAISS (`IndexFlatL2`) for semantic similarity retrieval.
- **Data Processing & Storage:** Pandas, NumPy, SQLite (`teamcare_data.db` with relational tables for reports, logs, policies, and action plans).
- **Reporting & Export:** FPDF (with Arabic/Hebrew reshaper & bidi for proper RTL layout), CSV exports.
- **Automation & Alerts:** Python-dotenv, Requests (Telegram Bot API).

---

## 📂 Project Architecture

```text
teamcare-ai/
│
├── app.py              # Main Streamlit application entry point
├── ai_engine.py        # LangGraph ReAct agent, Gemini analysis, FAISS policy RAG
├── tools.py            # Typed LangChain tools for SQL, analytics, RAG & operations
├── style_utils.py      # Custom CSS styling, theme & RTL chat adjustments
├── pdf_utils.py        # Executive PDF report generator with Hebrew support
├── database.py         # Database initialization and data management
├── charts_utils.py     # Visual analytics and Plotly chart rendering
├── utils.py            # Helper utilities, file handling & Telegram alerts
├── requirements.txt    # Project dependencies
└── .env.example        # Environment variables template
```

---

## ⚙️ Installation & Setup

```Bash
pip install -r requirements.txt
```

Configure Environment Variables:
Create a .env file in the root directory based on the following template:

```Bash
GEMINI_API_KEY=your_google_gemini_api_key
ADMIN_CODE=your_secure_admin_passcode
TELEGRAM_TOKEN=your_telegram_bot_token (Optional)
TELEGRAM_CHAT_ID=your_telegram_chat_id (Optional)
```

Run the Application:

```Bash
streamlit run app.py
```

---

## 📄 License

This project is developed as an advanced AI-driven portfolio project.
