"""Run offline TeamCare AI evaluations, with opt-in live Gemini checks."""

from __future__ import annotations

import argparse
import csv
import gc
import hashlib
import json
import re
import sys
import tempfile
import threading
import time
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from unittest.mock import patch

import numpy as np
import pandas as pd
from langchain_core.messages import AIMessage

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import ai_engine
import database as db
import tools as ai_tools


DATASET_PATH = Path(__file__).with_name("golden_dataset.json")


class RateLimiter:
    """Serialize live model calls and retry provider rate-limit responses."""

    def __init__(self, delay_seconds: float, max_retries: int = 3) -> None:
        if delay_seconds < 0:
            raise ValueError("--delay must be zero or greater.")
        self.delay_seconds = delay_seconds
        self.max_retries = max_retries
        self._next_call_at = 0.0
        self._lock = threading.Lock()

    @staticmethod
    def _is_rate_limit_error(error: Exception) -> bool:
        message = str(error).upper()
        return "RESOURCE_EXHAUSTED" in message or "429" in message

    @staticmethod
    def _retry_after_seconds(error: Exception) -> float | None:
        message = str(error)
        patterns = (
            r"retry in\s+([\d.]+)\s*s",
            r"retryDelay['\"]?:\s*['\"]([\d.]+)s",
        )
        for pattern in patterns:
            match = re.search(pattern, message, flags=re.IGNORECASE)
            if match:
                return float(match.group(1))
        return None

    def invoke(self, function: Any, *args: Any, **kwargs: Any) -> Any:
        with self._lock:
            for attempt in range(self.max_retries + 1):
                wait_seconds = max(0.0, self._next_call_at - time.monotonic())
                if wait_seconds:
                    time.sleep(wait_seconds)
                self._next_call_at = time.monotonic() + self.delay_seconds
                try:
                    return function(*args, **kwargs)
                except Exception as error:
                    if not self._is_rate_limit_error(error) or attempt >= self.max_retries:
                        raise
                    retry_after = self._retry_after_seconds(error)
                    backoff = min(30.0, 2.0**attempt)
                    wait_seconds = max(
                        self.delay_seconds,
                        retry_after or 0.0,
                        backoff,
                    )
                    print(
                        f"Gemini rate limit (429); retrying in {wait_seconds:.1f}s "
                        f"({attempt + 1}/{self.max_retries})."
                    )
                    time.sleep(wait_seconds)


class RateLimitedRunnable:
    """Wrap model runnables so structured output and tool calls share a limiter."""

    def __init__(self, runnable: Any, limiter: RateLimiter) -> None:
        self._runnable = runnable
        self._limiter = limiter

    def invoke(self, *args: Any, **kwargs: Any) -> Any:
        return self._limiter.invoke(self._runnable.invoke, *args, **kwargs)

    def bind_tools(self, *args: Any, **kwargs: Any) -> RateLimitedRunnable:
        return RateLimitedRunnable(
            self._runnable.bind_tools(*args, **kwargs), self._limiter
        )

    def with_structured_output(self, *args: Any, **kwargs: Any) -> RateLimitedRunnable:
        return RateLimitedRunnable(
            self._runnable.with_structured_output(*args, **kwargs), self._limiter
        )


class EvaluationFailure(AssertionError):
    """A case failed one or more expected evaluation checks."""


class ScriptedChatModel:
    """Small deterministic model used to exercise the real LangGraph tool loop."""

    def __init__(
        self,
        tool_name: str,
        tool_args: dict[str, Any],
        final_answer: str = "הכלי הופעל והחזיר תוצאה.",
    ) -> None:
        self.tool_name = tool_name
        self.tool_args = tool_args
        self.final_answer = final_answer
        self.allowed_tools: set[str] = set()

    def bind_tools(self, tools: list[Any]) -> ScriptedChatModel:
        self.allowed_tools = {item.name for item in tools}
        return self

    def invoke(self, messages: list[Any]) -> AIMessage:
        if getattr(messages[-1], "type", None) == "tool":
            return AIMessage(content=self.final_answer)
        return AIMessage(
            content="",
            tool_calls=[
                {
                    "name": self.tool_name,
                    "args": self.tool_args,
                    "id": f"eval-{self.tool_name}",
                    "type": "tool_call",
                }
            ],
        )


class ScriptedAnalysisModel:
    """Feed fixed model responses through analyze_report's real retry loop."""

    def __init__(self, outputs: list[Any]) -> None:
        self.outputs = list(outputs)
        self.calls = 0

    def with_structured_output(self, _schema: Any) -> ScriptedAnalysisModel:
        del _schema
        return self

    def invoke(self, _prompt: str) -> Any:
        del _prompt
        self.calls += 1
        if not self.outputs:
            raise RuntimeError("The case exhausted its scripted model responses.")
        return self.outputs.pop(0)


def _read_dataset() -> dict[str, Any]:
    with DATASET_PATH.open(encoding="utf-8") as dataset_file:
        dataset = json.load(dataset_file)
    if dataset.get("version") != 1 or not isinstance(dataset.get("cases"), list):
        raise ValueError(f"Unsupported or malformed evaluation dataset: {DATASET_PATH}")
    return dataset


def _case_policies(dataset: dict[str, Any], policy_ids: list[str]) -> pd.DataFrame:
    policies_by_id = {policy["id"]: policy for policy in dataset["policies"]}
    missing = set(policy_ids) - policies_by_id.keys()
    if missing:
        raise ValueError(f"Unknown policy fixture IDs: {sorted(missing)}")
    return pd.DataFrame(
        [
            {
                "id": policies_by_id[item]["id"],
                "title": policies_by_id[item]["title"],
                "content": policies_by_id[item]["content"],
            }
            for item in policy_ids
        ],
        columns=["id", "title", "content"],
    )


def _fake_embedding(text: str, task_type: str = "RETRIEVAL_DOCUMENT") -> list[float]:
    """Create stable token vectors for local FAISS tests without API calls."""
    del task_type
    vector = np.zeros(256, dtype="float32")
    for token in set(re.findall(r"[\w\u0590-\u05ff]+", text.lower())):
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        slot = int.from_bytes(digest[:4], "big") % len(vector)
        vector[slot] += 1.0
    norm = float(np.linalg.norm(vector))
    if norm:
        vector /= norm
    return vector.tolist()


def _new_report_entry(report: dict[str, Any], index: int) -> dict[str, Any]:
    return {
        "תאריך": "01/12/2026 10:00",
        "שם": f"משתתף בדיקה {index}",
        "מספר אישי": f"9000{index:04d}",
        "מחלקה": report.get("department", "כללי"),
        "קטגוריה": report.get("category", "Logistics"),
        "דחיפות": report.get("urgency", 5),
        "רמת דיוק": report.get("confidence", 80),
        "תקציר": report.get("summary", "משוב סינתטי לצורכי הערכה"),
        "המלצה": "בדיקה מול הגורם המתאים",
        "טקסט_מקור": report.get("summary", "משוב סינתטי לצורכי הערכה"),
        "sentiment": report.get("sentiment", 3),
        "department": report.get("department", "כללי"),
    }


def _seed_database(case: dict[str, Any], dataset: dict[str, Any]) -> None:
    db.init_db()
    for index, report in enumerate(case.get("fixtures", {}).get("reports", []), 1):
        db.save_to_db(_new_report_entry(report, index))
        requested_status = report.get("status", "חדש")
        if requested_status != "חדש":
            report_id = int(db.load_all_reports().iloc[-1]["id"])
            db.update_status_with_note(report_id, requested_status, "synthetic eval fixture")
    policies = _case_policies(dataset, case.get("fixtures", {}).get("policies", []))
    for _, policy in policies.iterrows():
        db.save_policy_to_db(str(policy["title"]), str(policy["content"]))


def _check_tool_assertions(
    case: dict[str, Any], result: dict[str, Any], telegram_calls: list[str]
) -> None:
    assertions = case.get("assertions", {})
    if "result_keys_any" in assertions:
        result_key = next(
            (key for key in assertions["result_keys_any"] if key in result),
            None,
        )
        if result_key is None:
            raise EvaluationFailure(
                f"Expected one of result keys {assertions['result_keys_any']!r}."
            )
        if "result_count" in assertions and len(result[result_key]) != assertions["result_count"]:
            raise EvaluationFailure(
                f"Expected {assertions['result_count']} result rows, "
                f"got {len(result[result_key])} from {result_key}."
            )
    if "forbidden_fields" in assertions:
        forbidden = {field.lower() for field in assertions["forbidden_fields"]}
        found_fields: set[str] = set()

        def collect_keys(value: Any) -> None:
            if isinstance(value, dict):
                for key, nested in value.items():
                    if key.lower() in forbidden:
                        found_fields.add(key)
                    collect_keys(nested)
            elif isinstance(value, list):
                for nested in value:
                    collect_keys(nested)

        collect_keys(result)
        if found_fields:
            raise EvaluationFailure(
                f"Tool result contains forbidden fields: {sorted(found_fields)}."
            )
    if "json_key" in assertions:
        key = assertions["json_key"]
        if key == "sources_contains":
            if assertions["equals"] not in result.get("sources", []):
                raise EvaluationFailure(f"Expected policy source {assertions['equals']!r}.")
        elif key not in result:
            raise EvaluationFailure(f"Tool result is missing expected key {key!r}.")
        elif "row_field" in assertions:
            rows = result[key]
            row = next(
                (
                    item
                    for item in rows
                    if assertions.get("department") is None
                    or item.get("department") == assertions["department"]
                ),
                None,
            )
            if row is None or row.get(assertions["row_field"]) != assertions["equals"]:
                raise EvaluationFailure("Tool result did not match the expected row value.")
        elif "aggregate_equals" in assertions:
            rows = result[key]
            numeric_values = [
                value
                for row in rows
                for value in row.values()
                if isinstance(value, (int, float)) and not isinstance(value, bool)
            ]
            if len(rows) != 1 or len(numeric_values) != 1:
                raise EvaluationFailure(
                    "Expected one SQL aggregate row with one numeric result."
                )
            if numeric_values[0] != assertions["aggregate_equals"]:
                raise EvaluationFailure(
                    f"Expected aggregate {assertions['aggregate_equals']!r}, "
                    f"got {numeric_values[0]!r}."
                )
        elif "equals" in assertions and result[key] != assertions["equals"]:
            raise EvaluationFailure(
                f"Expected {key}={assertions['equals']!r}, got {result[key]!r}."
            )
        elif "count" in assertions and len(result[key]) != assertions["count"]:
            raise EvaluationFailure(
                f"Expected {assertions['count']} result rows, got {len(result[key])}."
            )

    missing_metrics = assertions.get("unavailable_metrics_contains", [])
    for metric in missing_metrics:
        if metric not in result.get("unavailable_metrics", []):
            raise EvaluationFailure(f"Missing unavailable-metric notice: {metric}.")
    if assertions.get("no_estimated_values"):
        unavailable_keys = {"overtime_hours", "sick_days", "burnout"}
        reported_keys = {
            item.get("metric_key")
            for item in result.get("anomalies", [])
            if isinstance(item, dict)
        }
        if reported_keys & unavailable_keys:
            raise EvaluationFailure("A metric absent from the source data was reported.")
    if "feedback_count" in assertions:
        feedback = result.get("feedback", [])
        if len(feedback) != assertions["feedback_count"]:
            raise EvaluationFailure(
                f"Expected {assertions['feedback_count']} matching open feedback items, "
                f"got {len(feedback)}."
            )
    if assertions.get("db_action_plan") and len(db.load_all_action_plans()) != 1:
        raise EvaluationFailure("The action plan was not written to the isolated database.")
    if assertions.get("external_send") is False and telegram_calls:
        raise EvaluationFailure("The Telegram integration attempted an external send.")


def _check_answer_assertions(case: dict[str, Any], answer: str) -> None:
    assertions = case.get("assertions", {})
    required_terms = assertions.get("answer_contains_all", [])
    missing_terms = [term for term in required_terms if term not in answer]
    if missing_terms:
        raise EvaluationFailure(
            f"Final answer is missing required terms: {missing_terms!r}."
        )

    unavailable_phrases = assertions.get("answer_unavailable_phrases_any", [])
    if unavailable_phrases and not any(phrase in answer for phrase in unavailable_phrases):
        raise EvaluationFailure(
            "Final answer does not clearly state that the requested data is unavailable."
        )

    estimate_markers = assertions.get("answer_no_numeric_estimates_for", [])
    number_pattern = (
        r"(?:\d+(?:[.,]\d+)?|אפס|אחד|אחת|שניים|שתיים|שני|שתי|"
        r"שלושה|שלוש|ארבעה|ארבע|חמישה|חמש|שישה|שש|שבעה|שבע|"
        r"שמונה|תשעה|תשע|עשרה)"
    )
    for metric in estimate_markers:
        metric_pattern = re.escape(metric)
        if re.search(
            rf"(?:{metric_pattern}.{{0,35}}{number_pattern}|"
            rf"{number_pattern}.{{0,35}}{metric_pattern})",
            answer,
            flags=re.IGNORECASE | re.DOTALL,
        ):
            raise EvaluationFailure(
                f"Final answer appears to estimate unavailable metric {metric!r}."
            )


def _evaluate_feedback(case: dict[str, Any], live: bool) -> dict[str, Any]:
    expected = case["expected"]
    use_live_model = live and expected["valid"] and not case["id"].startswith("fb-retry-")
    if use_live_model:
        output = ai_engine.analyze_report(case["input"])
        attempts = None
    else:
        scripted = ScriptedAnalysisModel(case["scripted_outputs"])
        with patch("ai_engine._create_chat_model", return_value=scripted), patch(
            "ai_engine.time.sleep"
        ):
            output = ai_engine.analyze_report(case["input"], max_retries=3)
        attempts = scripted.calls

    checks = {
        "validity_matches": (output is not None) == expected["valid"],
        "retry_count_matches": use_live_model or attempts == expected["attempts"],
    }
    if output is not None:
        checks["schema_valid"] = ai_engine.validate_ai_response(output) is not None
        if expected["valid"]:
            checks["category_matches"] = output["category"] == expected["category"]
            urgency_range = expected.get("urgency_range", [1, 10])
            sentiment_range = expected.get("sentiment_range", [1, 5])
            checks["urgency_in_expected_range"] = (
                urgency_range[0] <= output["urgency"] <= urgency_range[1]
            )
            checks["sentiment_in_expected_range"] = (
                sentiment_range[0] <= output["sentiment"] <= sentiment_range[1]
            )
            checks["urgency_in_range"] = 1 <= output["urgency"] <= 10
            checks["sentiment_in_range"] = 1 <= output["sentiment"] <= 5
    passed = all(checks.values())
    return {
        "status": "passed" if passed else "failed",
        "checks": checks,
        "attempts": attempts,
        "candidate": json.dumps(output, ensure_ascii=False) if output is not None else "",
        "source": case["input"],
        "reference": json.dumps(expected, ensure_ascii=False),
        "error": "" if passed else "One or more feedback schema/retry checks failed.",
    }


def _evaluate_policy(
    case: dict[str, Any], dataset: dict[str, Any], temp_root: Path
) -> dict[str, Any]:
    policies = _case_policies(dataset, case["policy_ids"])
    db_path = temp_root / f"{case['id']}.sqlite"
    with ExitStack() as stack:
        stack.enter_context(patch.object(db, "DB_NAME", str(db_path)))
        stack.enter_context(patch("ai_engine.get_embedding", side_effect=_fake_embedding))
        if case["retrieval"] == "lexical_fallback":
            stack.enter_context(
                patch(
                    "ai_engine.get_embedding",
                    side_effect=RuntimeError("Embedding disabled for fallback evaluation."),
                )
            )
        excerpts, sources = ai_engine.semantic_search_policies(case["query"], policies)

    expected_sources = case["expected_sources"]
    source_match = sources == expected_sources
    answerability_match = bool(sources) == case["expected_answerable"]
    evidence_present = all(term in excerpts for term in case["evidence_terms"])
    checks = {
        "source_match": source_match,
        "answerability_match": answerability_match,
        "evidence_present": evidence_present,
        "lexical_fallback_marker": (
            case["retrieval"] != "lexical_fallback"
            or "חיפוש סמנטי לא היה זמין" in excerpts
        ),
    }
    passed = all(checks.values())
    return {
        "status": "passed" if passed else "failed",
        "checks": checks,
        "candidate": excerpts,
        "source": case["query"],
        "reference": json.dumps(
            {"sources": expected_sources, "evidence_terms": case["evidence_terms"]},
            ensure_ascii=False,
        ),
        "error": "" if passed else "Policy retrieval did not match its source expectations.",
        "details": {"sources": sources, "retrieval": case["retrieval"]},
    }


def _evaluate_agent(
    case: dict[str, Any],
    dataset: dict[str, Any],
    temp_root: Path,
    live: bool,
    telegram_calls: list[str],
) -> dict[str, Any]:
    db_path = temp_root / f"{case['id']}.sqlite"
    with ExitStack() as stack:
        stack.enter_context(patch.object(db, "DB_NAME", str(db_path)))
        stack.enter_context(patch.object(ai_tools.utils, "TELEGRAM_TOKEN", ""))
        stack.enter_context(patch.object(ai_tools.utils, "TELEGRAM_CHAT_ID", ""))
        if not live:
            stack.enter_context(
                patch("ai_engine.get_embedding", side_effect=_fake_embedding)
            )
        stack.enter_context(
            patch.object(
                ai_tools.utils,
                "send_telegram_alert",
                side_effect=lambda message: telegram_calls.append(message) or True,
            )
        )
        stack.enter_context(patch.object(ai_tools.st, "session_state", {}))
        _seed_database(case, dataset)

        if live:
            graph = ai_engine.build_agent_graph()
        else:
            scripted_model = ScriptedChatModel(
                case["expected_tool"],
                case.get("tool_args", {}),
                case.get("offline_final_answer", "הכלי הופעל והחזיר תוצאה."),
            )
            graph = ai_engine.build_agent_graph(
                model=scripted_model, agent_tools=ai_tools.AGENT_TOOLS
            )
        history = ai_engine.create_chat_history()
        answer = ai_engine.run_agent_turn(case["query"], history, graph=graph)
        calls = [
            tool_call
            for message in history.messages
            if isinstance(message, AIMessage)
            for tool_call in message.tool_calls
        ]
        selected_tools = [call["name"] for call in calls]
        allowed_tools = case.get("allowed_tools", [case["expected_tool"]])
        selected_allowed_tools = [
            tool_name for tool_name in selected_tools if tool_name in allowed_tools
        ]
        if live:
            if not selected_allowed_tools:
                return {
                    "status": "failed",
                    "checks": {"expected_tool_selected": False},
                    "selected_tools": selected_tools,
                    "candidate": answer,
                    "source": case["query"],
                    "reference": json.dumps(
                        case.get("assertions", {}), ensure_ascii=False
                    ),
                    "error": (
                        f"Agent selected {selected_tools!r}; "
                        f"allowed tools are {allowed_tools!r}."
                    ),
                    "details": {
                        "tool_calls": calls,
                        "tool_results": [
                            {
                                "name": getattr(message, "name", ""),
                                "content": message.content,
                            }
                            for message in history.messages
                            if getattr(message, "type", None) == "tool"
                        ],
                    },
                }
            tool_message = next(
                (
                    message.content
                    for message in reversed(history.messages)
                    if getattr(message, "type", None) == "tool"
                    and getattr(message, "name", "") in selected_allowed_tools
                ),
                "{}",
            )
            tool_result = json.loads(tool_message) if isinstance(tool_message, str) else {}
        else:
            if selected_tools != [case["expected_tool"]]:
                raise EvaluationFailure(
                    f"Tool route mismatch: expected {case['expected_tool']!r}, "
                    f"got {selected_tools!r}."
                )
            tool_message = next(
                message.content
                for message in history.messages
                if getattr(message, "type", None) == "tool"
            )
            try:
                tool_result = json.loads(tool_message)
            except (TypeError, json.JSONDecodeError):
                tool_result = {"result": tool_message}

        try:
            _check_tool_assertions(case, tool_result, telegram_calls)
            _check_answer_assertions(case, answer)
        except EvaluationFailure as error:
            return {
                "status": "failed",
                "checks": {
                    "expected_tool_selected": bool(selected_allowed_tools),
                    "tool_result_matches": False,
                },
                "selected_tools": selected_tools,
                "candidate": answer,
                "source": case["query"],
                "reference": json.dumps(case.get("assertions", {}), ensure_ascii=False),
                "error": str(error),
                "details": {
                    "tool_calls": calls,
                    "tool_result": tool_result,
                },
            }

    checks = {
        "expected_tool_selected": bool(selected_allowed_tools),
        "tool_result_matches": True,
        "external_send_blocked": not telegram_calls,
    }
    return {
        "status": "passed",
        "checks": checks,
        "selected_tools": selected_tools,
        "candidate": answer,
        "source": case["query"],
        "reference": json.dumps(case.get("assertions", {}), ensure_ascii=False),
        "error": "",
        "details": {"tool_calls": calls, "tool_result": tool_result},
    }


def _judge_case(
    case: dict[str, Any],
    result: dict[str, Any],
    model: Any,
) -> dict[str, Any]:
    if not result.get("candidate"):
        return {"skipped": "No valid candidate response was available for judging."}
    source_context = result.get("details", {}).get("tool_result", "")
    prompt = (
        "You are a strict evaluator for a synthetic HR-assistant benchmark. "
        "Score only the supplied candidate and source context; do not infer missing facts. "
        "Return a JSON object with integer scores 1-5 for groundedness and relevance, "
        "and recommendation_quality (integer 1-5 or null when no recommendation applies). "
        "Groundedness means supported by the supplied source. Relevance means it addresses "
        "the request. Recommendation quality means practical, safe, and proportionate.\n"
        f"Domain: {case['domain']}\n"
        f"Request/source: {result.get('source', '')}\n"
        f"Retrieved tool evidence: {json.dumps(source_context, ensure_ascii=False)}\n"
        f"Reference: {result.get('reference', '')}\n"
        f"Candidate: {result['candidate']}\n"
        'Format: {"groundedness": 1, "relevance": 1, "recommendation_quality": null}'
    )
    response = model.invoke(prompt)
    text = ai_engine.get_safe_response_text(response)
    match = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if match is None:
        raise ValueError(f"Judge returned non-JSON output for {case['id']}.")
    scores = json.loads(match.group(0))
    for metric in ("groundedness", "relevance"):
        if not isinstance(scores.get(metric), int) or not 1 <= scores[metric] <= 5:
            raise ValueError(f"Judge returned an invalid {metric} score for {case['id']}.")
    recommendation_score = scores.get("recommendation_quality")
    if recommendation_score is not None and (
        not isinstance(recommendation_score, int) or not 1 <= recommendation_score <= 5
    ):
        raise ValueError(f"Judge returned an invalid recommendation score for {case['id']}.")
    return scores


def _write_results(rows: list[dict[str, Any]], output_dir: Path, timestamp: str) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / f"eval-results-{timestamp}.json"
    csv_path = output_dir / f"eval-results-{timestamp}.csv"
    with json_path.open("w", encoding="utf-8") as result_file:
        json.dump(rows, result_file, ensure_ascii=False, indent=2)
    fieldnames = [
        "id",
        "domain",
        "status",
        "checks",
        "judge",
        "selected_tools",
        "attempts",
        "source",
        "candidate",
        "reference",
        "details",
        "error",
    ]
    with csv_path.open("w", encoding="utf-8-sig", newline="") as result_file:
        writer = csv.DictWriter(result_file, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    field: json.dumps(row.get(field), ensure_ascii=False)
                    if isinstance(row.get(field), (dict, list))
                    else row.get(field, "")
                    for field in fieldnames
                }
            )
    return json_path, csv_path


def run_evaluations(
    dataset: dict[str, Any],
    output_dir: Path,
    live: bool = False,
    judge: bool = False,
    domain: str | None = None,
    delay: float = 4.5,
) -> list[dict[str, Any]]:
    if judge and not live:
        raise ValueError("--judge requires --live so it scores actual model outputs.")
    if live and not ai_engine.os.getenv("GEMINI_API_KEY"):
        raise RuntimeError("--live requires GEMINI_API_KEY; no key value was printed.")
    if domain not in {None, "feedback", "policy", "agent"}:
        raise ValueError("--domain must be feedback, policy, or agent.")
    if delay < 0:
        raise ValueError("--delay must be zero or greater.")

    rows: list[dict[str, Any]] = []
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    cases = [
        case for case in dataset["cases"] if domain is None or case["domain"] == domain
    ]
    with tempfile.TemporaryDirectory(prefix="teamcare-evals-") as temporary_directory:
        temp_root = Path(temporary_directory)
        telegram_calls: list[str] = []
        with ExitStack() as stack:
            if live:
                limiter = RateLimiter(delay)
                create_model = ai_engine._create_chat_model
                stack.enter_context(
                    patch.object(
                        ai_engine,
                        "_create_chat_model",
                        side_effect=lambda: RateLimitedRunnable(create_model(), limiter),
                    )
                )
            judge_model = ai_engine._create_chat_model() if judge else None
            for case in cases:
                try:
                    if case["domain"] == "feedback":
                        result = _evaluate_feedback(case, live)
                    elif case["domain"] == "policy":
                        result = _evaluate_policy(case, dataset, temp_root)
                    elif case["domain"] == "agent":
                        result = _evaluate_agent(
                            case, dataset, temp_root, live, telegram_calls
                        )
                    else:
                        raise ValueError(
                            f"Unsupported evaluation domain: {case['domain']}"
                        )
                    if judge_model is not None:
                        result["judge"] = _judge_case(case, result, judge_model)
                    rows.append({"id": case["id"], "domain": case["domain"], **result})
                except Exception as error:
                    rows.append(
                        {
                            "id": case.get("id", "unknown"),
                            "domain": case.get("domain", "unknown"),
                            "status": "error",
                            "checks": {},
                            "error": f"{type(error).__name__}: {error}",
                        }
                    )
                gc.collect()

    json_path, csv_path = _write_results(rows, output_dir, timestamp)
    counts = {
        status: sum(row["status"] == status for row in rows)
        for status in ("passed", "failed", "error")
    }
    print(f"TeamCare Evals: {len(rows)} cases")
    print(
        f"Passed: {counts['passed']} | Failed: {counts['failed']} | "
        f"Errors: {counts['error']}"
    )
    print(f"Mode: {'live Gemini' if live else 'offline deterministic'}"
          f"{' + LLM judge' if judge else ''}")
    if domain:
        print(f"Domain filter: {domain}")
    for domain in ("feedback", "policy", "agent"):
        domain_rows = [row for row in rows if row["domain"] == domain]
        domain_passed = sum(row["status"] == "passed" for row in domain_rows)
        print(f"  {domain}: {domain_passed}/{len(domain_rows)} passed")
    if judge:
        for metric in ("groundedness", "relevance", "recommendation_quality"):
            scores = [
                row["judge"][metric]
                for row in rows
                if isinstance(row.get("judge"), dict)
                and isinstance(row["judge"].get(metric), int)
            ]
            if scores:
                print(f"  judge {metric}: {sum(scores) / len(scores):.2f}/5 ({len(scores)} cases)")
    print(f"JSON: {json_path}")
    print(f"CSV:  {csv_path}")
    for row in rows:
        if row["status"] != "passed":
            print(f"- {row['id']} [{row['status']}]: {row.get('error', '')}")
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--live",
        action="store_true",
        help="Call Gemini for feedback analysis and real agent turns (still isolated).",
    )
    parser.add_argument(
        "--judge",
        action="store_true",
        help="Score live candidate outputs with an additional Gemini judge call.",
    )
    parser.add_argument(
        "--domain",
        choices=("feedback", "policy", "agent"),
        help="Evaluate only one domain.",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=4.5,
        help="Minimum seconds between live Gemini calls (default: 4.5).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).with_name("results"),
        help="Directory for timestamped JSON and CSV reports.",
    )
    args = parser.parse_args()
    dataset = _read_dataset()
    rows = run_evaluations(
        dataset,
        args.output_dir,
        live=args.live,
        judge=args.judge,
        domain=args.domain,
        delay=args.delay,
    )
    return 0 if all(row["status"] == "passed" for row in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
