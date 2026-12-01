"""Restricted LangChain tools for HR data, policy retrieval, and operations."""

import html
import json
import math
import re
import sqlite3
import time
from datetime import date
from pathlib import Path
from typing import Any, Literal

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from langchain_core.tools import tool

import database as db
import utils


_METRIC_COLUMNS = {
    "burnout": ("burnout_score", "burnout", "burnout_index"),
    "overtime_hours": ("overtime_hours", "overtime"),
    "sick_days": ("sick_days", "sick_leave_days", "absence_days"),
    "urgency": ("urgency",),
    "sentiment": ("sentiment",),
}
_METRIC_LABELS = {
    "burnout": "שחיקה",
    "overtime_hours": "שעות נוספות",
    "sick_days": "ימי מחלה/היעדרות",
    "urgency": "דחיפות פניות",
    "sentiment": "סנטימנט",
}
_SENSITIVE_REPORT_COLUMNS = {
    "name",
    "personal_id",
    "summary",
    "action_item",
    "original_text",
    "history",
    "file_path",
}
_ANALYTICS_GROUPS = {"department", "category", "status", "month"}
_ANALYTICS_METRICS = {"urgency", "sentiment", "confidence", "count"}
_AGGREGATIONS = {"mean", "count", "sum", "min", "max"}
_ANOMALY_HALF_LIFE_DAYS = 90
_MIN_FEEDBACK_COSINE_SIMILARITY = 0.35
_TOOL_ACTIVITY = {
    "run_sql_query": "בודק נתונים במאגר הארגוני",
    "search_company_policies_rag": "מחפש במאגר הנהלים",
    "run_pandas_analysis": "מחשב מדדים וניתוחים",
    "detect_organizational_anomalies": "מאתר חריגות בין מחלקות",
    "investigate_department_root_cause": "בודק משובים פתוחים במחלקה",
    "generate_comparison_chart": "מכין גרף השוואתי",
    "log_action_plan": "מתעד תוכנית פעולה",
    "send_telegram_alert": "שולח התראה לצוות",
}


def _json_result(value: Any) -> str:
    """Serialize a tool result consistently for the model."""
    return json.dumps(value, ensure_ascii=False, default=str)


def _redact_feedback_summary(summary: str, employee_name: str) -> str:
    """Remove direct identifiers before feedback summaries reach embeddings/LLM."""
    redacted = summary
    if employee_name.strip():
        redacted = re.sub(
            rf"(?<!\w){re.escape(employee_name.strip())}(?!\w)",
            "[שם הוסר]",
            redacted,
            flags=re.IGNORECASE,
        )
    redacted = re.sub(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b", "[דוא״ל הוסר]", redacted)
    redacted = re.sub(
        r"(?<!\w)(?:\+?\d[\d().\s-]{5,}\d)(?!\w)", "[מספר הוסר]", redacted
    )
    return redacted[:1200]


def _read_only_authorizer(
    action: int, arg1: str | None, arg2: str | None, database_name: str | None, source: str | None
) -> int:
    """Allow SELECT-only SQL and deny access to direct identifiers and free text."""
    allowed = {
        sqlite3.SQLITE_SELECT,
        sqlite3.SQLITE_READ,
        sqlite3.SQLITE_FUNCTION,
        sqlite3.SQLITE_RECURSIVE,
    }
    if action not in allowed:
        return sqlite3.SQLITE_DENY
    if (
        action == sqlite3.SQLITE_READ
        and arg1 == "reports"
        and (arg2 or "").lower() in _SENSITIVE_REPORT_COLUMNS
    ):
        return sqlite3.SQLITE_DENY
    return sqlite3.SQLITE_OK


@tool
def run_sql_query(query: str, parameters: list[str | int | float | None] | None = None) -> str:
    """Run a bounded, read-only SQL SELECT against the application SQLite database.

    Use this for precise questions about stored counts, statuses, dates, and
    aggregates that are not covered by the analytics tool. Use ``?`` placeholders
    and pass their values in ``parameters``; never interpolate user input into SQL.
    The ``reports`` table columns are ``id``, ``date``, ``name``, ``personal_id``,
    ``category``, ``urgency``, ``confidence``, ``summary``, ``action_item``,
    ``original_text``, ``status``, ``sentiment``, ``history``, ``file_path``,
    and ``department``. Its statuses are Hebrew values: ``חדש`` (new),
    ``בטיפול`` (in progress), and ``סגור`` (closed). The ``date`` column is
    stored as ``DD/MM/YYYY HH:MM`` text. There is no stored ``month`` column:
    for monthly grouping, use ``run_pandas_analysis(group_by="month")``, which
    derives month from ``date``. Do not query ``month`` as a SQL column.
    The ``policies`` table contains ``id``, ``title``, ``content``,
    ``uploaded_date``, and ``updated_date``. The ``action_plans`` table contains
    ``id``, ``department``, ``summary``, ``action_item``, ``due_date``,
    ``created_at``, and ``status``; its status values are ``פתוחה``, ``בטיפול``,
    and ``הושלמה``.
    To inspect the schema, query ``sqlite_master`` (for example
    ``SELECT name, sql FROM sqlite_master WHERE type = 'table'``). The tool denies
    writes and access to employee names, identifiers, report summaries,
    recommendations, original feedback text, audit histories, and uploaded-file
    paths. Never use SQL to read feedback summaries or investigate feedback;
    use ``investigate_department_root_cause`` for open feedback in a department.
    At most 100 rows are returned.

    Args:
        query: A single SELECT or WITH...SELECT statement with optional placeholders.
        parameters: Primitive values bound to ``?`` placeholders, in order.
    """
    statement = query.strip()
    if not statement or len(statement) > 10_000:
        raise ValueError("Query must contain 1-10000 characters.")
    if not re.match(r"(?is)^(select|with)\b", statement):
        raise ValueError("Only SELECT and WITH...SELECT queries are allowed.")
    bound_values = parameters or []
    if len(bound_values) > 50 or any(
        value is not None and not isinstance(value, (str, int, float))
        for value in bound_values
    ):
        raise ValueError("Parameters must be up to 50 strings, numbers, or nulls.")

    db_uri = f"{Path(db.DB_NAME).resolve().as_uri()}?mode=ro"
    started_at = time.monotonic()
    with sqlite3.connect(db_uri, uri=True) as connection:
        connection.set_authorizer(_read_only_authorizer)
        connection.set_progress_handler(
            lambda: int(time.monotonic() - started_at > 5),
            1_000,
        )
        try:
            cursor = connection.execute(statement, bound_values)
            columns = [column[0] for column in cursor.description or []]
            rows = cursor.fetchmany(101)
        except sqlite3.Error as error:
            raise ValueError(f"Read-only SQL query failed: {error}") from error

    truncated = len(rows) > 100
    return _json_result(
        {
            "columns": columns,
            "rows": [dict(zip(columns, row)) for row in rows[:100]],
            "truncated": truncated,
        }
    )


@tool
def search_company_policies_rag(query: str, top_k: int = 3) -> str:
    """Search official company policies and handbooks using the policy FAISS RAG.

    Use this tool when a response depends on a company rule, benefit, procedure,
    or handbook. Returns relevant excerpts and source document titles. It does
    not search employee feedback.

    Args:
        query: The policy question, preferably phrased in the employee's language.
        top_k: Maximum number of matching policy excerpts (1-10).
    """
    if not query.strip():
        raise ValueError("query cannot be empty.")
    if not 1 <= top_k <= 10:
        raise ValueError("top_k must be between 1 and 10.")

    import ai_engine

    snippets, sources = ai_engine.semantic_search_policies(query, top_k=top_k)
    return _json_result({"sources": sources, "excerpts": snippets})


@tool
def run_pandas_analysis(
    group_by: Literal["department", "category", "status", "month"] = "department",
    metric: Literal["urgency", "sentiment", "confidence", "count"] = "count",
    aggregation: Literal["mean", "count", "sum", "min", "max"] = "mean",
) -> str:
    """Calculate approved aggregates over employee-report data with Pandas.

    Use this for department/category/status comparisons and monthly trends.
    Supported grouping fields are department, category, status, and month.
    ``month`` is derived from the ``reports.date`` text column (stored as
    ``DD/MM/YYYY HH:MM``); it is not a physical SQLite column. Report statuses
    are Hebrew values: ``חדש`` (new), ``בטיפול`` (in progress), and ``סגור``
    (closed).
    Supported measures are urgency, sentiment, confidence, and report count.
    No Python code is evaluated and employee identifiers or original feedback
    text are not returned.

    Args:
        group_by: Whitelisted dimension to group report records by.
        metric: Numeric report field to aggregate, or ``count`` for report totals.
        aggregation: Allowed aggregate: mean, count, sum, min, or max.
    """
    if group_by not in _ANALYTICS_GROUPS:
        raise ValueError("Unsupported group_by field.")
    if metric not in _ANALYTICS_METRICS:
        raise ValueError("Unsupported metric.")
    if aggregation not in _AGGREGATIONS:
        raise ValueError("Unsupported aggregation.")
    if metric == "count" and aggregation != "count":
        raise ValueError("Use aggregation='count' when metric='count'.")

    reports = db.load_all_reports()
    if reports.empty:
        return _json_result({"groups": [], "message": "אין נתוני פניות לניתוח."})
    if group_by == "month":
        if "date" not in reports.columns:
            raise ValueError("Report dates are unavailable.")
        reports = reports.copy()
        parsed_dates = pd.to_datetime(reports["date"], dayfirst=True, errors="coerce")
        reports["month"] = parsed_dates.dt.to_period("M").astype(str)
        reports = reports[reports["month"] != "NaT"]
    elif group_by not in reports.columns:
        raise ValueError(f"Group field '{group_by}' is unavailable.")

    group_values = reports[group_by].fillna("לא צוין")
    if metric == "count":
        results = (
            reports.assign(_group=group_values)
            .groupby("_group", dropna=False)
            .size()
            .rename("count")
            .reset_index()
            .rename(columns={"_group": group_by})
        )
    else:
        if metric not in reports.columns:
            raise ValueError(f"Metric '{metric}' is unavailable.")
        values = pd.to_numeric(reports[metric], errors="coerce")
        usable = reports.assign(_group=group_values, _metric=values).dropna(subset=["_metric"])
        results = (
            usable.groupby("_group", dropna=False)["_metric"]
            .agg(aggregation)
            .rename(f"{aggregation}_{metric}")
            .reset_index()
            .rename(columns={"_group": group_by})
        )

    return _json_result({"groups": results.to_dict(orient="records")})


@tool
def detect_organizational_anomalies(threshold: float = 2.0) -> str:
    """Find department outliers using recency-weighted Z-scores.

    Department averages use exponential decay with a 90-day half-life, so recent
    reports have more influence than older ones. Results compare each department
    with the rest of the organization and report percentage gaps. Missing
    overtime, burnout, or sick-leave fields are reported as unavailable.

    Args:
        threshold: Minimum absolute Z-score for a result (must be positive).
    """
    if not math.isfinite(threshold) or threshold <= 0:
        raise ValueError("threshold must be greater than zero.")

    reports = db.load_all_reports()
    if reports.empty or "department" not in reports.columns:
        return _json_result(
            {
                "anomalies": [],
                "evaluated_metrics": [],
                "unavailable_metrics": list(_METRIC_LABELS.values()),
                "message": "אין מספיק נתוני פניות עם מחלקה לחישוב חריגות.",
            }
        )

    reports = reports.copy()
    reports["department"] = reports["department"].fillna("").astype(str).str.strip()
    reports = reports[reports["department"] != ""]
    if "date" in reports.columns:
        report_dates = pd.to_datetime(reports["date"], dayfirst=True, errors="coerce")
        age_days = (
            (pd.Timestamp.now().normalize() - report_dates)
            .dt.total_seconds()
            .div(86_400)
            .clip(lower=0)
        )
        reports["_recency_weight"] = np.power(
            2.0, -age_days.fillna(_ANOMALY_HALF_LIFE_DAYS) / _ANOMALY_HALF_LIFE_DAYS
        )
    else:
        reports["_recency_weight"] = 1.0

    anomalies: list[dict[str, Any]] = []
    evaluated_metrics: list[str] = []
    unavailable_metrics: list[str] = []

    for metric, candidates in _METRIC_COLUMNS.items():
        column = next((name for name in candidates if name in reports.columns), None)
        if column is None:
            unavailable_metrics.append(_METRIC_LABELS[metric])
            continue
        values = pd.to_numeric(reports[column], errors="coerce")
        valid = reports.loc[
            values.notna(), ["department", "_recency_weight"]
        ].copy()
        valid[metric] = values[values.notna()]
        valid["_weighted_metric"] = valid[metric] * valid["_recency_weight"]
        department_totals = valid.groupby("department").agg(
            weighted_metric=("_weighted_metric", "sum"),
            total_weight=("_recency_weight", "sum"),
        )
        department_means = (
            department_totals["weighted_metric"] / department_totals["total_weight"]
        )
        if len(department_means) < 2:
            unavailable_metrics.append(_METRIC_LABELS[metric])
            continue

        evaluated_metrics.append(_METRIC_LABELS[metric])
        population_std = float(department_means.std(ddof=0))
        for department, department_value in department_means.items():
            peer_values = valid.loc[valid["department"] != department, metric]
            if peer_values.empty:
                continue
            peer_records = valid.loc[valid["department"] != department]
            peer_average = float(
                peer_records["_weighted_metric"].sum()
                / peer_records["_recency_weight"].sum()
            )
            z_score = (
                (float(department_value) - float(department_means.mean())) / population_std
                if population_std
                else 0.0
            )
            if abs(z_score) < threshold:
                continue
            difference_percent = (
                (float(department_value) - peer_average) / abs(peer_average) * 100
                if peer_average
                else None
            )
            anomalies.append(
                {
                    "department": department,
                    "metric": _METRIC_LABELS[metric],
                    "metric_key": metric,
                    "department_average": round(float(department_value), 2),
                    "organization_peer_average": round(peer_average, 2),
                    "difference_percent": round(difference_percent, 2)
                    if difference_percent is not None
                    else None,
                    "z_score": round(z_score, 2),
                    "direction": "מעל הממוצע" if department_value > peer_average else "מתחת לממוצע",
                    "report_count": int((valid["department"] == department).sum()),
                }
            )

    anomalies.sort(key=lambda item: abs(item["z_score"]), reverse=True)
    return _json_result(
        {
            "anomalies": anomalies,
            "evaluated_metrics": evaluated_metrics,
            "unavailable_metrics": unavailable_metrics,
            "threshold": threshold,
            "recency_half_life_days": _ANOMALY_HALF_LIFE_DAYS,
        }
    )


@tool
def investigate_department_root_cause(
    department: str, query: str, top_k: int = 5
) -> str:
    """Retrieve open feedback matching an anomaly from one department via FAISS.

    Only open reports for the named department are searched. Results exclude
    employee names and identifiers. Use this when asked to investigate feedback
    or root causes for a department, including when there may be no matching
    open reports. This is the only supported tool for reading feedback summaries;
    do not try to retrieve them with ``run_sql_query``. An empty result means no
    matching open feedback was found. Do not query for a physical ``month``
    column; this tool does not require SQL and searches only open feedback for
    the specified department.

    Args:
        department: Exact department name from the reports.
        query: Short symptom, metric, or subject to search for semantically.
        top_k: Number of feedback excerpts to return (1-20).
    """
    department = department.strip()
    query = query.strip()
    if not department or not query:
        raise ValueError("department and query are required.")
    if not 1 <= top_k <= 20:
        raise ValueError("top_k must be between 1 and 20.")

    feedback = db.load_department_feedback(
        department, open_only=True, include_names=True
    )
    if feedback.empty:
        return _json_result({"department": department, "feedback": []})

    import ai_engine
    import faiss

    records: list[dict[str, str]] = []
    embeddings: list[list[float]] = []
    for _, row in feedback.iterrows():
        safe_summary = _redact_feedback_summary(
            str(row.get("summary", "")), str(row.get("name", ""))
        )
        content = " | ".join(
            value
            for value in (str(row.get("category", "")).strip(), safe_summary.strip())
            if value and value.lower() != "nan"
        )
        if not content:
            continue
        embedding = ai_engine.get_embedding(content)
        if embedding is None:
            raise RuntimeError("לא ניתן ליצור embeddings עבור המשובים.")
        embeddings.append(embedding)
        records.append(
            {
                "date": str(row.get("date", "")),
                "category": str(row.get("category", "")),
                "summary": safe_summary,
                "feedback": safe_summary,
                "status": str(row.get("status", "")),
            }
        )
    if not records:
        return _json_result({"department": department, "feedback": []})

    query_embedding = ai_engine.get_embedding(
        query, task_type="RETRIEVAL_QUERY"
    )
    if query_embedding is None:
        raise RuntimeError("לא ניתן ליצור embedding לשאילתת החיפוש.")
    matrix = np.asarray(embeddings, dtype="float32")
    query_vector = np.asarray([query_embedding], dtype="float32")
    if matrix.shape[1] != query_vector.shape[1]:
        raise ValueError("משובי המחלקה ושאילתת החיפוש אינם משתמשים באותו embedding.")
    faiss.normalize_L2(matrix)
    faiss.normalize_L2(query_vector)
    index = faiss.IndexFlatIP(matrix.shape[1])
    index.add(matrix)
    similarities, indices = index.search(
        query_vector, min(top_k, len(records))
    )
    results = [
        {**records[int(index)], "similarity": round(float(similarity), 4)}
        for similarity, index in zip(similarities[0], indices[0])
        if int(index) >= 0 and similarity >= _MIN_FEEDBACK_COSINE_SIMILARITY
    ]
    return _json_result(
        {
            "department": department,
            "feedback": results,
            **(
                {}
                if results
                else {"message": "לא נמצאו משובים פתוחים עם התאמה סמנטית מספקת."}
            ),
        }
    )


@tool
def generate_comparison_chart(
    metric: Literal["urgency", "sentiment", "confidence"] = "urgency",
    comparison: Literal["department", "over_time"] = "department",
    departments: list[str] | None = None,
) -> str:
    """Build an interactive Plotly report comparison and store it for Streamlit.

    Args:
        metric: Numeric report column, commonly ``urgency`` or ``sentiment``.
        comparison: Compare department averages or monthly department trends.
        departments: Optional department names to include.
    """
    if comparison not in {"department", "over_time"}:
        raise ValueError("comparison must be 'department' or 'over_time'.")
    reports = db.load_all_reports()
    if reports.empty:
        raise ValueError("אין נתונים זמינים ליצירת גרף.")
    if metric not in reports.columns or "department" not in reports.columns:
        raise ValueError("המדד או נתוני המחלקות אינם זמינים.")
    reports[metric] = pd.to_numeric(reports[metric], errors="coerce")
    reports = reports.dropna(subset=[metric, "department"])
    if departments:
        reports = reports[reports["department"].isin(departments)]
    if reports.empty:
        raise ValueError("לא נמצאו נתונים מתאימים לבחירה.")

    if comparison == "department":
        aggregated = reports.groupby("department", as_index=False)[metric].mean()
        figure = px.bar(aggregated, x="department", y=metric, color="department")
    else:
        if "date" not in reports.columns:
            raise ValueError("תאריכי הדיווח אינם זמינים להשוואה.")
        parsed_dates = pd.to_datetime(reports["date"], dayfirst=True, errors="coerce")
        reports = reports.assign(_period=parsed_dates.dt.to_period("M").astype(str))
        reports = reports[reports["_period"] != "NaT"]
        if reports.empty:
            raise ValueError("לא נמצאו תאריכים תקינים ליצירת גרף.")
        aggregated = reports.groupby(["_period", "department"], as_index=False)[metric].mean()
        figure = px.line(
            aggregated, x="_period", y=metric, color="department", markers=True
        )

    figure.update_layout(margin=dict(t=45, b=24, l=20, r=20))
    st.session_state["generated_comparison_chart"] = figure
    return _json_result(
        {
            "success": True,
            "message": "הגרף נוצר ונשמר להצגה בצ'אט.",
            "metric": metric,
            "comparison": comparison,
            "figure_json": figure.to_json(),
        }
    )


@tool
def log_action_plan(department: str, summary: str, action_item: str, due_date: str) -> str:
    """Record an approved HR action plan in SQLite with an ISO-format due date.

    Only use this tool when the manager explicitly asks to record or create a
    follow-up task. First search relevant company policies and base the task and
    deadline on the retrieved policy requirements. The date must be ``YYYY-MM-DD``.

    Args:
        department: Department responsible for the action.
        summary: Short context and reason for the action.
        action_item: Concrete next step to be tracked.
        due_date: Due date in ISO ``YYYY-MM-DD`` format.
    """
    department = department.strip()
    summary = summary.strip()
    action_item = action_item.strip()
    try:
        normalized_due_date = due_date.strip()
        parsed_due_date = date.fromisoformat(normalized_due_date)
    except (AttributeError, ValueError) as error:
        raise ValueError("due_date must be a valid ISO date (YYYY-MM-DD).") from error
    if parsed_due_date.isoformat() != normalized_due_date:
        raise ValueError("due_date must use the ISO date format YYYY-MM-DD.")
    if not department or not summary or not action_item:
        raise ValueError("department, summary, and action_item are required.")

    entry_id = db.save_action_plan(
        department, summary, action_item, parsed_due_date.isoformat()
    )
    return _json_result(
        {
            "success": True,
            "id": entry_id,
            "department": department,
            "summary": summary,
            "action_item": action_item,
            "due_date": parsed_due_date.isoformat(),
            "status": "פתוחה",
        }
    )


@tool
def send_telegram_alert(urgency: int, department: str, summary: str) -> str:
    """Send an HTML-escaped Telegram alert for an explicitly requested urgent case.

    Only sends for urgency scores of 8 or higher and only when Telegram is
    configured. Do not include employee names, IDs, or original report text.
    Use this tool only when the manager explicitly requests a notification.

    Args:
        urgency: Urgency score from 1 to 10; this tool requires 8 or higher.
        department: Department associated with the urgent issue.
        summary: Brief, non-identifying summary to include in the alert.
    """
    if not 1 <= urgency <= 10:
        raise ValueError("urgency must be between 1 and 10.")
    if urgency < 8:
        raise ValueError("Telegram alerts are restricted to urgency 8 and above.")
    department = department.strip()[:120]
    summary = summary.strip()[:1_000]
    if not department or not summary:
        raise ValueError("department and summary are required.")
    if not utils.TELEGRAM_TOKEN or not utils.TELEGRAM_CHAT_ID:
        return _json_result(
            {"success": False, "message": "Telegram is not configured; no alert was sent."}
        )

    message = (
        "<b>Urgent TeamCare alert</b>\n"
        f"<b>Department:</b> {html.escape(department)}\n"
        f"<b>Urgency:</b> {urgency}/10\n"
        f"<b>Summary:</b> {html.escape(summary)}"
    )
    sent = utils.send_telegram_alert(message)
    return _json_result(
        {
            "success": sent,
            "message": "Alert sent." if sent else "Alert could not be sent; check the Telegram connection.",
        }
    )


AGENT_TOOLS = [
    run_sql_query,
    search_company_policies_rag,
    run_pandas_analysis,
    detect_organizational_anomalies,
    investigate_department_root_cause,
    generate_comparison_chart,
    log_action_plan,
    send_telegram_alert,
]
