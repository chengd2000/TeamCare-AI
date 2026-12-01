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
  - Action plan follow-up with open and overdue metrics, a status filter (Open, In Progress, Completed), status updates, and access-log auditing.
  - Advanced filtering and search capabilities (including department filtering).
- **📚 Semantic RAG Company Policies Management:** HR managers can upload, edit, and delete company policies; changes are audited, and policy records remain in SQLite.
- **💬 AI Chat Assistant (LangGraph ReAct):** Ask questions by typing or recording speech, which Gemini transcribes into an editable question. A conversational Gemini agent can plan and chain database, Pandas analytics, policy RAG, and operational tools across a session. Streamlit shows tool activity without exposing model chain-of-thought.
- **🧰 Restricted Agent Tools:** Read-only parameterized SQL, approved Pandas aggregates, FAISS policy search and anonymized department-feedback summaries, interactive in-chat Plotly comparisons, dated action plans, and explicitly requested Telegram alerts. Metrics not collected by the application (such as overtime and sick days) are reported as unavailable rather than estimated.
- **📈 Visual Analytics & PDF Reports:** Generates visual Plotly charts and exports fully formatted executive PDF reports with native Hebrew text support and RTL layout consistency.
- **🔒 Security & Auditing:** Secure access control with encrypted admin credentials, temporary cooldown after three consecutive failed admin logins, and comprehensive access logs.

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
├── app.py                  # Main Streamlit application entry point
├── ai_engine.py            # LangGraph ReAct agent, Gemini analysis, FAISS policy RAG
├── tools.py                # Typed LangChain tools for SQL, analytics, RAG & operations
├── style_utils.py          # Custom CSS styling, theme & RTL chat adjustments
├── pdf_utils.py            # Executive PDF report generator with Hebrew support
├── database.py             # Database initialization and data management
├── charts_utils.py         # Visual analytics and Plotly chart rendering
├── utils.py                # Helper utilities, file handling & Telegram alerts
│
├── evals/                  # Offline & live evaluation suite
│   ├── run_evals.py        # Evaluation runner (offline & live modes)
│   └── golden_dataset.json # Golden test cases & assertions
│
├── requirements.txt        # Project dependencies
└── .env.example            # Environment variables template
```

## 🔄 System Flow & Architecture

### 1. High-Level System Overview

```mermaid
flowchart LR
    UI["Streamlit UI<br/>app.py<br/>Employee · HR · chat"]
    AI["AI services<br/>ai_engine.py<br/>Gemini · policy RAG"]
    Agent["ReAct agent<br/>LangGraph · tools.py"]
    DB[("Data layer<br/>database.py<br/>SQLite")]

    UI -->|"Feedback"| AI
    AI -->|"Validated reports · policies"| DB
    UI <-->|"HR data"| DB
    UI <-->|"Chat · answer · chart"| Agent
    Agent <-->|"Model · embeddings"| AI
    Agent <-->|"Read · write actions"| DB

    classDef layer fill:#eff6ff,stroke:#64748b,stroke-width:2px,color:#0f172a,font-size:20px;
    class UI,AI,Agent,DB layer;
```

### 2. Feedback Analysis & Semantic RAG Pipeline

```mermaid
flowchart TD
    subgraph Feedback["Feedback analysis · app.py + ai_engine.py"]
        direction LR
        Employee["Employee<br/>feedback form"]
        Prompt["Prompt engineering<br/>Treat text as data"]
        Gemini["Google Gemini API<br/>Structured analysis"]
        Validate["Validate output<br/>Schema · score ranges"]
        Retry{"Valid?"}
        RetryPolicy["Retry<br/>Up to 3 attempts"]
        SaveReport["Save analyzed<br/>report"]
        Urgency{"Urgency<br/>≥ 8?"}
        Telegram["Telegram alert<br/>High urgency"]
        Submission["Submission<br/>result"]
        Failure["Analysis<br/>failure"]
    end

    subgraph PolicyRAG["Policy semantic RAG · ai_engine.py"]
        direction LR
        PolicyUpload["HR manages policies<br/>Upload · Edit · Delete"]
        PolicyDB[("SQLite<br/>policies")]
        LoadChunks["Load policies<br/>Split into chunks"]
        EmbedDocs["Gemini Embeddings<br/>gemini-embedding-2"]
        PolicyIndex[("FAISS index<br/>Persisted cache · rebuilt on change")]
        PolicyQuestion["Policy search<br/>query"]
        EmbedQuery["Embed query"]
        Results["Relevant excerpts<br/>and source titles"]
    end

    Employee --> Prompt --> Gemini --> Validate --> Retry
    Retry -->|"No"| RetryPolicy --> Gemini
    Retry -.->|"Retries exhausted"| Failure
    Retry -->|"Yes"| SaveReport
    SaveReport --> Urgency
    Urgency -->|"Yes"| Telegram --> Submission
    Urgency -->|"No"| Submission

    PolicyUpload --> PolicyDB
    PolicyDB --> LoadChunks --> EmbedDocs --> PolicyIndex
    PolicyQuestion --> EmbedQuery --> PolicyIndex --> Results
    Submission ~~~ PolicyUpload

    classDef input fill:#eff6ff,stroke:#60a5fa,stroke-width:2px,color:#0f172a,font-size:20px;
    classDef process fill:#f8fafc,stroke:#94a3b8,stroke-width:2px,color:#0f172a,font-size:20px;
    classDef ai fill:#eef2ff,stroke:#818cf8,stroke-width:2px,color:#0f172a,font-size:20px;
    classDef store fill:#fff7ed,stroke:#fb923c,stroke-width:2px,color:#0f172a,font-size:20px;
    class Employee,PolicyUpload,PolicyQuestion input;
    class Prompt,Validate,Retry,RetryPolicy,SaveReport,Urgency,Results,Submission,Failure process;
    class Gemini,EmbedDocs,EmbedQuery ai;
    class PolicyDB,PolicyIndex,Telegram store;
```

### 3. Autonomous HR Agent · LangGraph ReAct & Tools

```mermaid
flowchart TD
    subgraph Interaction["Conversation and ReAct loop"]
        direction LR
        HR["HR question"]
        Chat["Streamlit chat UI"]
        Memory["Session<br/>history"]
        Model["Gemini chat model"]
        Agent["LangGraph<br/>ReAct agent"]
        Decision{"Tool<br/>needed?"}
        Answer["Final answer"]
        HR --> Chat --> Memory --> Agent --> Model --> Decision
        Decision -->|"No"| Answer
    end

    subgraph Dispatch["Tool dispatch · tools.py"]
        direction TB
        ToolNode["LangGraph ToolNode"]
        DataTools["DATA TOOLS<br/>Read-only SQL<br/>Pandas metrics<br/>Anomaly scan"]
        RAGTools["RAG TOOLS<br/>Policy search · FAISS<br/>Department feedback search"]
        ActionTools["ACTIONS & CHARTS<br/>Plotly chart<br/>Action plan<br/>Urgent Telegram alert"]
        Observation["Tool observations"]
    end

    subgraph Resources["Data and rendering"]
        direction LR
        SQLite[("SQLite<br/>Reports · policies · plans")]
        PolicyFAISS[("Policy FAISS")]
        FeedbackFAISS[("Department feedback FAISS")]
        PlotlyFigure["Plotly figure"]
        SessionState["Streamlit session_state"]
        TelegramAPI["Telegram API"]
    end

    Progress["Streamlit tool progress"]

    Decision -->|"Yes"| ToolNode
    ToolNode --> DataTools & RAGTools & ActionTools

    DataTools --> SQLite
    RAGTools --> PolicyFAISS & FeedbackFAISS
    ActionTools --> PlotlyFigure & SQLite & TelegramAPI
    PlotlyFigure --> SessionState

    DataTools & RAGTools & ActionTools --> Observation
    Observation -.->|"Next turn"| Model
    Answer --> Chat
    SessionState -->|"Render chart under answer"| Chat
    ToolNode --> Progress --> Chat

    classDef ui fill:#eff6ff,stroke:#60a5fa,stroke-width:2px,color:#0f172a,font-size:20px;
    classDef agent fill:#eef2ff,stroke:#818cf8,stroke-width:2px,color:#0f172a,font-size:20px;
    classDef tool fill:#f0fdf4,stroke:#4ade80,stroke-width:2px,color:#0f172a,font-size:20px;
    classDef store fill:#fff7ed,stroke:#fb923c,stroke-width:2px,color:#0f172a,font-size:19px;
    class HR,Chat,Answer,Progress ui;
    class Memory,Model,Agent,Decision,ToolNode,Observation agent;
    class DataTools,RAGTools,ActionTools tool;
    class SQLite,PolicyFAISS,FeedbackFAISS,PlotlyFigure,SessionState,TelegramAPI store;
```

Policy records are stored in SQLite's `policies` table with `uploaded_date` (the original upload time) and nullable `updated_date` (set when edited). `init_db()` safely adds `updated_date` to existing databases and creates indexes for common report department/status filters and action-plan status/due-date lookups. Semantic policy search persists a FAISS index and its chunk metadata in a `.policy_index` directory next to the active SQLite database. A content fingerprint is checked against the current policy records before reuse; edits and deletions trigger a rebuild, and an empty policy collection clears the cache. If embeddings are unavailable, policy search falls back to lexical matching. Action plans are stored in SQLite's `action_plans` table and can be tracked as open, in progress, or completed; the HR dashboard highlights active plans past their ISO `YYYY-MM-DD` due date, filters the table by status, and logs status changes. Attachment downloads check whether the stored file still exists and show a warning if it has been removed. Admin access is temporarily locked after three consecutive failed code attempts. Agent SQL is read-only, while action plans are saved through the dedicated application database helper. The feedback investigation tool (`investigate_department_root_cause`) limits retrieval to open reports in the requested department. For readability, tool labels in diagram 3 are abbreviated: data tools are `run_sql_query`, `run_pandas_analysis`, and `detect_organizational_anomalies`; retrieval tools are `search_company_policies_rag` and `investigate_department_root_cause`; actions are `generate_comparison_chart`, `log_action_plan`, and `send_telegram_alert`.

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

---

## Notes

- **Interactive System Architecture:** Open [`teamcare_ai_architecture.html`](./teamcare_ai_architecture.html) in any browser to explore an interactive visual map of the system layers, data flows, and component-level design decisions.

---

## 🧪 Evaluation (Evals)

The independent evaluation suite under `evals/` checks feedback analysis,
policy retrieval, and LangGraph agent behavior without changing `app.py` or the
production database schema.

### What's included

- [`evals/golden_dataset.json`](./evals/golden_dataset.json): synthetic,
  non-identifying examples for feedback classification and validation/retry,
  policy questions with and without supporting evidence, and agent tool
  selection, missing-data handling, and department root-cause investigation.
- [`evals/run_evals.py`](./evals/run_evals.py): command-line runner with
  deterministic schema, score-range, retrieval, tool-selection, and data
  availability checks. Optional live runs can also use an LLM judge to score
  groundedness, relevance, and recommendation quality.
- `evals/results/`: timestamped JSON and CSV reports from each run. These local
  generated results are ignored by Git.

Every case that accesses application data uses a temporary SQLite database.
Policy indexes are stored beside those temporary databases and cleaned up after
the run. Offline mode uses scripted model outputs and local deterministic
embeddings; it makes no Gemini, embedding API, or Telegram requests. Telegram
sending is disabled in agent evaluations, including live mode.

### Running evaluations

Run the complete deterministic suite from the repository root:

```powershell
python evals\run_evals.py
```

The runner prints counts by domain and saves timestamped JSON and CSV results
under `evals/results/`. A non-zero exit code indicates failed or errored cases.
Run only one domain with `--domain feedback`, `--domain policy`, or
`--domain agent`; for example:

```powershell
python evals\run_evals.py --domain agent
```

For live Gemini feedback analysis and agent turns, set `GEMINI_API_KEY` in the
environment (or the root `.env`) and use `--live`:

```powershell
python evals\run_evals.py --live --domain feedback
```

Live mode makes external Gemini requests and may incur API costs. The
`fb-retry-*` cases remain scripted so they deterministically exercise the
validation/retry layer; `fb-valid-*` cases use live analysis and check expected
score ranges. Policy retrieval itself continues to use the local fixture
policies and deterministic retrieval setup.

Add `--judge` to score available candidate responses with Gemini for
groundedness, relevance, and recommendation quality:

```powershell
python evals\run_evals.py --live --judge --domain feedback
```

The live runner spaces model calls by 4.5 seconds by default to accommodate the
Free Tier limit of 15 requests per minute. A `429 RESOURCE_EXHAUSTED` response
is retried up to three times, honoring Gemini's retry delay when provided. Set
the interval with `--delay SECONDS` (for example, `--delay 5`); `--delay 0`
disables spacing and is not recommended for Free Tier use. You can combine
`--domain` with either live option to keep a run focused. For another output
location, pass `--output-dir PATH`.

### Adding or updating cases

Add a case with a unique `id` to the `cases` array in
[`evals/golden_dataset.json`](./evals/golden_dataset.json). Keep all inputs and
fixtures synthetic and non-identifying.

- **Feedback (`domain: "feedback"`):** provide `input`, `scripted_outputs`, and
  `expected`. Use intentionally malformed or out-of-range outputs followed by
  a valid output to test recovery; use three invalid outputs to test retry
  exhaustion. The analyzer allows up to three attempts. For live-capable
  `fb-valid-*` cases, use `urgency_range` and `sentiment_range` instead of exact
  score values because model assessments can vary.
- **Policy (`domain: "policy"`):** add any policy fixture under the top-level
  `policies` array, then reference it by ID. Set `retrieval` to `semantic`,
  `lexical_fallback`, or `empty_corpus`, and specify expected source titles,
  answerability, and evidence terms. Include unanswerable questions to verify
  abstention when the corpus has no supporting policy.
- **Agent (`domain: "agent"`):** provide the request, `expected_tool`, valid
  `tool_args`, synthetic fixture reports or policies, and `assertions` for the
  structured tool result. Use open and closed reports across departments to
  verify that root-cause investigation only returns open feedback for the
  requested department. Assert that metrics absent from the source data, such
  as overtime and sick days, are reported as unavailable rather than estimated.
  Assertions can also check the agent's final answer for an explicit
  unavailability statement and reject numeric estimates for those metrics.
  When more than one tool is appropriate, use `allowed_tools` to accept
  equivalent permitted routes, and assert that the returned tool data contains
  no sensitive fields.

After editing the dataset, run `python evals\run_evals.py` to validate the
complete offline suite.
