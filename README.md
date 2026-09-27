# TeamCare AI 🏢🤖

> An enterprise-grade employee welfare, feedback management, and executive decision-making platform powered by Google Gemini AI and Streamlit.

---

## 🌟 Overview

**TeamCare AI** is an intelligent HR and organizational wellbeing platform designed to bridge the gap between employees and management. By leveraging advanced generative AI models, the system automatically analyzes employee feedback, categorizes concerns, calculates urgency scores and sentiment metrics, and provides executives with deep operational insights through interactive dashboards, visual analytics, and conversational AI tools.

---

## ✨ Key Features

- **📝 Smart Employee Portal:** Allows employees to submit feedback or requests across various categories (Financial, Career, Family, Mental Wellbeing, Logistics, Medical) with file attachment support (`PDF`, `PNG`, `JPG`).
- **🤖 AI-Powered Analysis:** Automatically extracts summaries, actionable recommendations, confidence scores, urgency levels (1-10), and sentiment scores using **Google Gemini**.
- **🚨 Automated Alerts:** Sends instant real-time Telegram alerts for high-urgency reports ($\ge 8$).
- **📊 Executive Dashboard (HR View):**
  - Real-time metrics and KPI tracking.
  - Critical issues triage and status tracking (New, In Progress, Closed) with full audit trails (Audit Trail).
  - Advanced filtering and search capabilities.
- **💬 AI Chat Assistant:** Interactive conversational interface allowing managers to query organizational data and receive instant insights.
- **📈 Visual Analytics & PDF Reports:** Generates visual charts and exports fully formatted executive PDF reports with native Hebrew text support.
- **🛡️ Security & Auditing:** Secure access control with encrypted admin credentials and comprehensive access logs.

---

## 🛠️ Tech Stack

- **Frontend & UI:** Streamlit (Custom Light Mode, Glassmorphism CSS styling, responsive layout).
- **AI / LLM:** Google Generative AI (`gemini-flash-lite-latest`, LangChain/Chat sessions).
- **Data Processing & Storage:** Pandas, SQLite / Relational Database.
- **Reporting & Export:** FPDF (with Arabic/Hebrew reshaper & bidi for proper RTL layout), CSV exports.
- **Automation & Alerts:** Python-dotenv, Requests (Telegram Bot API).

---

## 📂 Project Architecture

```text
teamcare-ai/
│
├── app.py              # Main Streamlit application entry point
├── ai_engine.py        # Gemini AI analysis, Q&A, and chat session logic
├── style_utils.py      # Custom CSS styling, theme configuration, and headers
├── pdf_utils.py        # Executive PDF report generator with full Hebrew support
├── database.py         # Database initialization and data management
├── charts_utils.py     # Visual analytics and chart rendering
├── utils.py            # Helper utilities, file handling, and Telegram alerts
├── requirements.txt    # Project dependencies
└── .env.example        # Environment variables template
```

## ⚙️ Installation & Setup

Clone the repository:

```Bash
git clone [https://github.com/chengd2000/teamcare-ai.git](https://github.com/chengd2000/teamcare-ai.git)
cd teamcare-ai
```

Install dependencies:

```Bash
pip install -r requirements.txt
```

Configure Environment Variables:
Create a .env file in the root directory based on the following template:

```Bash
GEMINI_API_KEY=your_google_gemini_api_key
ADMIN_CODE=your_secure_admin_passcode
TELEGRAM_BOT_TOKEN=your_telegram_bot_token (Optional)
TELEGRAM_CHAT_ID=your_telegram_chat_id (Optional)
```

Run the Application:

```Bash
streamlit run app.py
```

## 📄 License

This project is developed as an advanced AI-driven portfolio project.
