from typing import Optional
import httpx

from app.config import settings
from app.services.scheduling.types import ConflictData


def generate_conflict_explanation(
    conflict: ConflictData,
    employee_name: Optional[str],
    brand_name: Optional[str],
    process_name: Optional[str],
) -> str:
    """Generate a clear natural-language explanation (deterministic, optionally LLM-enhanced)."""
    base = _deterministic_explanation(conflict, employee_name, brand_name, process_name)
    if not settings.OPENAI_API_KEY:
        return base
    try:
        resp = httpx.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
            json={
                "model": settings.OPENAI_MODEL,
                "messages": [
                    {
                        "role": "system",
                        "content": "You are an operations scheduling assistant. Rewrite the scheduling conflict into 2 concise sentences explaining why it happened and what the manager should do.",
                    },
                    {"role": "user", "content": f"{base} Suggested action: {conflict.suggested_resolution}"},
                ],
                "max_tokens": 120,
                "temperature": 0.2,
            },
            timeout=4.0,
        )
        if resp.status_code == 200:
            return resp.json()["choices"][0]["message"]["content"].strip()
    except Exception:
        pass
    return base


def _deterministic_explanation(
    conflict: ConflictData,
    employee_name: Optional[str],
    brand_name: Optional[str],
    process_name: Optional[str],
) -> str:
    b = brand_name or "the assigned brand"
    p = process_name or "the assigned process"
    e = employee_name or "the employee"

    if conflict.conflict_type == "COVERAGE_GAP":
        return (
            f"Brand {b} requires staffing for {p} on {conflict.date}, but zero eligible employees are scheduled. "
            f"This typically occurs when a single-resource employee is on leave or unavailable. {conflict.suggested_resolution}"
        )
    if conflict.conflict_type == "INSUFFICIENT_STAFFING":
        return (
            f"Brand {b} ({p}) on {conflict.date} is below its configured minimum staffing threshold. "
            f"{conflict.suggested_resolution}"
        )
    if conflict.conflict_type in ("LEAVE_CONFLICT", "COMP_OFF_CONFLICT"):
        return (
            f"{e} has an approved time-off record on {conflict.date} and cannot be scheduled for {b} ({p}). "
            f"{conflict.suggested_resolution}"
        )
    if conflict.conflict_type == "DOUBLE_BOOKING":
        return (
            f"{e} is assigned to overlapping shifts on {conflict.date}, violating single-responsibility constraints. "
            f"{conflict.suggested_resolution}"
        )
    return f"{conflict.description} {conflict.suggested_resolution}"

