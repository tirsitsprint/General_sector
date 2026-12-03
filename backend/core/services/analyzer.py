import re

OUTPUT_FIELDS = {"summary", "severity", "recommended_action", "confidence"}
SEVERITIES = {"low", "medium", "high"}


def validate_analysis(payload):
    if not isinstance(payload, dict) or set(payload) != OUTPUT_FIELDS:
        raise ValueError(
            f"Analysis output must contain exactly: {', '.join(sorted(OUTPUT_FIELDS))}."
        )
    if not isinstance(payload["summary"], str) or not payload["summary"].strip():
        raise ValueError("Analysis summary must be a non-empty string.")
    if (
        not isinstance(payload["severity"], str)
        or payload["severity"] not in SEVERITIES
    ):
        raise ValueError("Analysis severity must be low, medium, or high.")
    if (
        not isinstance(payload["recommended_action"], str)
        or not payload["recommended_action"].strip()
    ):
        raise ValueError("Analysis recommended_action must be a non-empty string.")
    if (
        isinstance(payload["confidence"], bool)
        or not isinstance(payload["confidence"], (float, int))
        or not 0 <= payload["confidence"] <= 1
    ):
        raise ValueError("Analysis confidence must be a number between 0 and 1.")
    return payload


def analyze_description(description):
    text = description.strip()
    if not text:
        raise ValueError("A non-empty defect description is required.")
    normalized = text.lower()
    high_priority = re.search(
        r"\b(fire|exposed wire|electric shock|sewage|flood|collapse)\b", normalized
    )
    severity = "high" if high_priority else "medium"
    action = (
        "Restrict access to the affected area and arrange an urgent qualified inspection."
        if high_priority
        else "Assign the relevant maintenance or service team and verify the repair during follow-up."
    )
    return validate_analysis(
        {
            "summary": text[:240],
            "severity": severity,
            "recommended_action": action,
            "confidence": 0.62,
        }
    )
