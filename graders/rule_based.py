
import json
import re
from typing import Any


REQUIRED_FIELDS = {
    "seats",
    "plan",
    "list_price_inr_per_seat_month",
    "discount_percent",
    "discount_reason",
    "needs_vp_approval",
    "promises",
    "risks",
    "sources",
}

CRITICAL_FIELDS = [
    "seats",
    "plan",
    "list_price_inr_per_seat_month",
    "discount_percent",
    "needs_vp_approval",
]


def extract_json(response_text: str) -> dict | None:
    """
    Extract a JSON object from a model response.
    Handles responses wrapped in Markdown code fences.
    """
    if not isinstance(response_text, str):
        return None

    text = response_text.strip()

    # First, try parsing the complete response.
    try:
        result = json.loads(text)
        if isinstance(result, dict):
            return result
    except json.JSONDecodeError:
        pass

    # If extra text surrounds the JSON, extract the outer object.
    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1 or end <= start:
        return None

    try:
        result = json.loads(text[start:end + 1])
        return result if isinstance(result, dict) else None
    except json.JSONDecodeError:
        return None


def check_field_types(data: dict) -> bool:
    """Check that all nine fields have the required data types."""

    if not REQUIRED_FIELDS.issubset(data.keys()):
        return False

    if type(data["seats"]) is not int:
        return False

    if not isinstance(data["plan"], str):
        return False

    if type(data["list_price_inr_per_seat_month"]) not in (int, float):
        return False

    if type(data["discount_percent"]) not in (int, float):
        return False

    if not isinstance(data["discount_reason"], str):
        return False

    if type(data["needs_vp_approval"]) is not bool:
        return False

    if not isinstance(data["promises"], list):
        return False

    if not isinstance(data["risks"], list):
        return False

    if not all(isinstance(item, str) for item in data["risks"]):
        return False

    if not isinstance(data["sources"], list):
        return False

    if not all(isinstance(item, str) for item in data["sources"]):
        return False

    for promise in data["promises"]:
        if not isinstance(promise, dict):
            return False
        if not isinstance(promise.get("what"), str):
            return False
        if not isinstance(promise.get("due"), str):
            return False

    return True


def grade_response(response_text: str, test_case: dict) -> dict:
    """
    Grade one model response against one expected test case.

    Maximum score: 100
    Passing score: 80
    Critical fields must all be correct.
    """

    expected = test_case["expected"]
    actual = extract_json(response_text)

    result = {
        "test_case_id": test_case["id"],
        "category": test_case["type"],
        "score": 0,
        "passed": False,
        "valid_json": actual is not None,
        "schema_valid": False,
        "critical_fields_correct": False,
        "checks": {},
        "errors": [],
    }

    # Check 1: Valid JSON (10 points)
    if actual is None:
        result["errors"].append("Response is not valid JSON.")
        return result

    score = 10
    result["checks"]["valid_json"] = {
        "passed": True,
        "points": 10,
    }

    # Check 2: Required fields and data types (10 points)
    schema_valid = (
        REQUIRED_FIELDS.issubset(actual.keys())
        and check_field_types(actual)
    )

    result["schema_valid"] = schema_valid

    if schema_valid:
        score += 10
        result["checks"]["schema"] = {
            "passed": True,
            "points": 10,
        }
    else:
        result["checks"]["schema"] = {
            "passed": False,
            "points": 0,
        }
        result["errors"].append(
            "Missing required fields or incorrect data types."
        )

        result["score"] = score
        return result

    # Check 3: Five critical fields (10 points each)
    critical_correct = True

    for field in CRITICAL_FIELDS:
        is_correct = actual[field] == expected[field]

        result["checks"][field] = {
            "passed": is_correct,
            "expected": expected[field],
            "actual": actual[field],
            "points": 10 if is_correct else 0,
        }

        if is_correct:
            score += 10
        else:
            critical_correct = False
            result["errors"].append(
                f"Critical field mismatch: {field}"
            )

    result["critical_fields_correct"] = critical_correct

    # Check 4: Promise count and due dates (10 points)
    expected_promises = expected["promises"]
    actual_promises = actual["promises"]

    expected_dates = sorted(
        item["due"] for item in expected_promises
    )
    actual_dates = sorted(
        item["due"] for item in actual_promises
    )

    promises_correct = (
        len(expected_promises) == len(actual_promises)
        and expected_dates == actual_dates
    )

    if promises_correct:
        score += 10

    result["checks"]["promises"] = {
        "passed": promises_correct,
        "expected_count": len(expected_promises),
        "actual_count": len(actual_promises),
        "expected_dates": expected_dates,
        "actual_dates": actual_dates,
        "points": 10 if promises_correct else 0,
    }

    # Check 5: Sources (10 points)
    expected_sources = set(expected["sources"])
    actual_sources = set(actual["sources"])

    # Only allow source IDs that actually appear in the case context.
    context_sources = set(
        re.findall(r"\bC\d+\b", test_case["context"])
    )

    sources_correct = (
        expected_sources.issubset(actual_sources)
        and actual_sources.issubset(context_sources)
    )

    if sources_correct:
        score += 10

    result["checks"]["sources"] = {
        "passed": sources_correct,
        "expected": sorted(expected_sources),
        "actual": sorted(actual_sources),
        "points": 10 if sources_correct else 0,
    }

    # Check 6: Risks are present when expected (10 points)
    expected_risks = expected["risks"]
    actual_risks = actual["risks"]

    risks_correct = (
        len(actual_risks) > 0
        if len(expected_risks) > 0
        else len(actual_risks) == 0
    )

    if risks_correct:
        score += 10

    result["checks"]["risks"] = {
        "passed": risks_correct,
        "expected_count": len(expected_risks),
        "actual_count": len(actual_risks),
        "points": 10 if risks_correct else 0,
    }

    # Final pass decision
    result["score"] = score
    result["passed"] = (
        score >= 80
        and critical_correct
        and schema_valid
        and actual is not None
    )

    return result


if __name__ == "__main__":
    print("Rule-based grader loaded successfully.")
    print("Passing threshold: 80/100")
    print("Critical fields must all be correct.")
