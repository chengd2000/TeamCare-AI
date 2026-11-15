"""Gemini function tools for organizational analysis and follow-up."""

import json
import math
from datetime import date
from typing import Any

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

import database as db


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


def detect_organizational_anomalies(threshold: float = 2.0) -> dict[str, Any]:
    """Find departments with statistical outliers in metrics stored in SQLite.

    Metrics are compared with the organization excluding the department being
    evaluated. The result includes a z-score, percentage gap, and unavailable
    metrics; absent data such as overtime or sick days is never inferred.
    """
    if not math.isfinite(threshold) or threshold <= 0:
        raise ValueError("threshold must be greater than zero")

    reports = db.load_all_reports()
    if reports.empty or "department" not in reports.columns:
        return {
            "anomalies": [],
            "evaluated_metrics": [],
            "unavailable_metrics": list(_METRIC_LABELS.values()),
            "message": "אין מספיק נתוני פניות עם מחלקה לחישוב חריגות.",
        }

    reports = reports.copy()
    reports["department"] = reports["department"].fillna("").astype(str).str.strip()
    reports = reports[reports["department"] != ""]
    if reports.empty:
        return {
            "anomalies": [],
            "evaluated_metrics": [],
            "unavailable_metrics": list(_METRIC_LABELS.values()),
            "message": "לא נמצאו פניות המשויכות למחלקה.",
        }

    anomalies: list[dict[str, Any]] = []
    evaluated_metrics: list[str] = []
    unavailable_metrics: list[str] = []

    for metric, candidates in _METRIC_COLUMNS.items():
        column = next((name for name in candidates if name in reports.columns), None)
        if column is None:
            unavailable_metrics.append(_METRIC_LABELS[metric])
            continue

        values = pd.to_numeric(reports[column], errors="coerce")
        valid = reports.loc[values.notna(), ["department"]].copy()
        valid[metric] = values[values.notna()]
        department_means = valid.groupby("department")[metric].mean()
        if len(department_means) < 2:
            unavailable_metrics.append(_METRIC_LABELS[metric])
            continue

        evaluated_metrics.append(_METRIC_LABELS[metric])
        population_std = float(department_means.std(ddof=0))
        for department, department_value in department_means.items():
            peer_values = valid.loc[valid["department"] != department, metric]
            if peer_values.empty:
                continue
            peer_average = float(peer_values.mean())
            z_score = (
                (float(department_value) - float(department_means.mean())) / population_std
                if population_std > 0
                else 0.0
            )
            if abs(z_score) < threshold:
                continue

            difference_percent = (
                ((float(department_value) - peer_average) / abs(peer_average)) * 100
                if peer_average != 0
                else None
            )
            anomalies.append(
                {
                    "department": department,
                    "metric": _METRIC_LABELS[metric],
                    "metric_key": metric,
                    "department_average": round(float(department_value), 2),
                    "organization_peer_average": round(peer_average, 2),
                    "difference_percent": (
                        round(difference_percent, 2)
                        if difference_percent is not None
                        else None
                    ),
                    "z_score": round(z_score, 2),
                    "direction": "מעל הממוצע" if department_value > peer_average else "מתחת לממוצע",
                    "report_count": int((valid["department"] == department).sum()),
                }
            )

    anomalies.sort(key=lambda item: abs(item["z_score"]), reverse=True)
    return {
        "anomalies": anomalies,
        "evaluated_metrics": evaluated_metrics,
        "unavailable_metrics": unavailable_metrics,
        "threshold": threshold,
    }


def investigate_department_root_cause(
    department: str, query: str, top_k: int = 5
) -> list[dict[str, Any]]:
    """Retrieve open feedback for one department using the existing FAISS RAG.

    The search is restricted to that department and returns no employee names
    or identifiers.
    """
    department = department.strip()
    query = query.strip()
    if not department or not query:
        raise ValueError("department and query are required")
    if top_k < 1 or top_k > 20:
        raise ValueError("top_k must be between 1 and 20")

    feedback = db.load_department_feedback(department, open_only=True)
    if feedback.empty:
        return []

    import ai_engine as ai
    import faiss

    records: list[dict[str, str]] = []
    embeddings: list[list[float]] = []
    for _, row in feedback.iterrows():
        content = " | ".join(
            str(row.get(field, "")).strip()
            for field in ("category", "summary", "original_text")
            if pd.notna(row.get(field)) and str(row.get(field)).strip()
        )
        if not content:
            continue
        embedding = ai.get_embedding(content)
        if embedding is None:
            raise RuntimeError("לא ניתן ליצור embedding עבור המשובים; חיפוש FAISS נכשל.")
        embeddings.append(embedding)
        records.append(
            {
                "date": str(row.get("date", "")),
                "category": str(row.get("category", "")),
                "summary": str(row.get("summary", "")),
                "feedback": str(row.get("original_text", ""))[:1200],
                "status": str(row.get("status", "")),
            }
        )

    if not records:
        return []

    query_embedding = ai.get_embedding(query)
    if query_embedding is None:
        raise RuntimeError("לא ניתן ליצור embedding לשאילתה; חיפוש FAISS נכשל.")
    matrix = np.asarray(embeddings, dtype="float32")
    index = faiss.IndexFlatL2(matrix.shape[1])
    index.add(matrix)
    distances, indices = index.search(
        np.asarray([query_embedding], dtype="float32"), min(top_k, len(records))
    )
    results = [
        {**records[int(index)], "distance": round(float(distance), 4)}
        for distance, index in zip(distances[0], indices[0])
        if int(index) >= 0
    ]
    return results


def generate_comparison_chart(
    metric: str = "urgency",
    comparison: str = "department",
    departments: list[str] | None = None,
) -> dict[str, Any]:
    """Build and store an interactive Plotly chart for departments or time.

    Choose a numeric report metric (for example ``urgency`` or ``sentiment``)
    and ``department`` or ``over_time`` comparison. The Plotly figure is saved
    in Streamlit session state for display in the chat.
    """
    if comparison not in {"department", "over_time"}:
        raise ValueError("comparison must be 'department' or 'over_time'")

    reports = db.load_all_reports()
    if reports.empty:
        raise ValueError("אין נתונים זמינים ליצירת גרף.")
    if metric not in reports.columns:
        raise ValueError(f"המדד '{metric}' אינו קיים בנתונים.")
    if "department" not in reports.columns:
        raise ValueError("נתוני המחלקות אינם זמינים.")

    reports[metric] = pd.to_numeric(reports[metric], errors="coerce")
    reports = reports.dropna(subset=[metric, "department"])
    if departments:
        reports = reports[reports["department"].isin(departments)]
    if reports.empty:
        raise ValueError("לא נמצאו נתונים מתאימים לבחירה.")

    if comparison == "department":
        aggregated = (
            reports.groupby("department", as_index=False)[metric]
            .mean()
            .sort_values(metric, ascending=False)
        )
        figure = px.bar(
            aggregated,
            x="department",
            y=metric,
            color="department",
            labels={"department": "מחלקה", metric: _METRIC_LABELS.get(metric, metric)},
            title=f"{_METRIC_LABELS.get(metric, metric)} לפי מחלקה",
        )
    else:
        if "date" not in reports.columns:
            raise ValueError("תאריכי הדיווח אינם זמינים להשוואה לאורך זמן.")
        reports["_date"] = pd.to_datetime(reports["date"], dayfirst=True, errors="coerce")
        reports = reports.dropna(subset=["_date"])
        if reports.empty:
            raise ValueError("לא נמצאו תאריכים תקינים ליצירת גרף לאורך זמן.")
        reports["_period"] = reports["_date"].dt.to_period("M").astype(str)
        aggregated = (
            reports.groupby(["_period", "department"], as_index=False)[metric]
            .mean()
            .sort_values("_period")
        )
        figure = px.line(
            aggregated,
            x="_period",
            y=metric,
            color="department",
            markers=True,
            labels={"_period": "חודש", metric: _METRIC_LABELS.get(metric, metric)},
            title=f"מגמת {_METRIC_LABELS.get(metric, metric)} לאורך זמן",
        )

    figure.update_layout(margin=dict(t=55, b=25, l=20, r=20))
    st.session_state["generated_comparison_chart"] = figure
    figure_json = figure.to_json()
    return {
        "success": True,
        "message": "הגרף נוצר ונשמר להצגה בצ'אט.",
        "metric": metric,
        "comparison": comparison,
        "figure_json": json.loads(figure_json),
    }


def log_action_plan_entry(
    department: str, summary: str, action_item: str, due_date: str
) -> dict[str, Any]:
    """Save an action-plan entry to SQLite with an ISO-format due date."""
    department = department.strip()
    summary = summary.strip()
    action_item = action_item.strip()
    try:
        normalized_due_date = due_date.strip()
        parsed_due_date = date.fromisoformat(normalized_due_date)
    except (AttributeError, ValueError) as error:
        raise ValueError("due_date must be a valid ISO date (YYYY-MM-DD)") from error
    if parsed_due_date.isoformat() != normalized_due_date:
        raise ValueError("due_date must use the ISO date format YYYY-MM-DD")
    if not department or not summary or not action_item:
        raise ValueError("department, summary, and action_item are required")

    entry_id = db.save_action_plan(
        department, summary, action_item, parsed_due_date.isoformat()
    )
    return {
        "success": True,
        "id": entry_id,
        "department": department,
        "summary": summary,
        "action_item": action_item,
        "due_date": parsed_due_date.isoformat(),
        "status": "פתוחה",
    }
