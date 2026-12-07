
import csv
import json
import sys
from pathlib import Path
from collections import defaultdict

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from graders.rule_based import grade_response


DATASET_PATH = BASE_DIR / "module-4" / "datasets" / "extended_tickets.json"
RESULTS_DIR = BASE_DIR / "module-4" / "results" / "extended_evaluation"
OUTPUT_DIR = BASE_DIR / "module-4" / "results" / "extended_grading"

PASS_MARK = 80


def load_json(path):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)


def main():
    cases = load_json(DATASET_PATH)
    case_lookup = {case["id"]: case for case in cases}

    all_results = []

    print("=" * 65)
    print("MODULE 4 EXTENDED RULE-BASED EVALUATION")
    print("=" * 65)

    for provider in ["gemini", "groq"]:

        provider_dir = RESULTS_DIR / provider

        for case_id, test_case in case_lookup.items():

            for run_number in range(1, 4):

                response_path = (
                    provider_dir /
                    f"{case_id}_run{run_number}.json"
                )

                if not response_path.exists():
                    print("Missing:", response_path)
                    continue

                saved_result = load_json(response_path)

                if saved_result.get("status") != "success":
                    print("Unsuccessful response:", response_path)
                    continue

                response_text = saved_result.get("response", "")

                grading = grade_response(
                    response_text,
                    test_case
                )

                record = {
                    "provider": provider,
                    "model": saved_result.get("model"),
                    "test_case_id": case_id,
                    "category": test_case["type"],
                    "run_number": run_number,
                    "score": grading["score"],
                    "passed": grading["passed"],
                    "valid_json": grading["valid_json"],
                    "schema_valid": grading["schema_valid"],
                    "critical_fields_correct": (
                        grading["critical_fields_correct"]
                    ),
                    "checks": grading["checks"],
                    "errors": grading["errors"],
                    "source_trace_id": saved_result.get("source_trace_id"),
                    "failure_type": saved_result.get("failure_type"),
                    "retry_recovered": saved_result.get("retry_recovered", False)
                }

                all_results.append(record)

                print(
                    f"{provider.upper()} | {case_id} | "
                    f"Run {run_number} | "
                    f"Score: {grading['score']} | "
                    f"Passed: {grading['passed']}"
                )

    # Save detailed results.
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    json_path = OUTPUT_DIR / "rule_based_results.json"
    save_json(json_path, all_results)

    # Save spreadsheet-friendly CSV.
    csv_path = OUTPUT_DIR / "rule_based_results.csv"

    columns = [
        "provider",
        "model",
        "test_case_id",
        "category",
        "run_number",
        "score",
        "passed",
        "valid_json",
        "schema_valid",
        "critical_fields_correct",
        "errors",
    ]

    with open(csv_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()

        for record in all_results:
            row = record.copy()
            row["errors"] = " | ".join(row["errors"])
            writer.writerow({
                column: row.get(column)
                for column in columns
            })

    # Aggregate results by model and category.
    summary = defaultdict(
        lambda: defaultdict(
            lambda: {
                "total": 0,
                "passed": 0,
                "failed": 0,
                "total_score": 0,
            }
        )
    )

    for record in all_results:
        provider = record["provider"]
        category = record["category"]

        item = summary[provider][category]

        item["total"] += 1
        item["total_score"] += record["score"]

        if record["passed"]:
            item["passed"] += 1
        else:
            item["failed"] += 1

    print("\n" + "=" * 65)
    print("MODULE 4 EXTENDED GRADING SUMMARY")
    print("=" * 65)

    summary_output = {}

    for provider in ["gemini", "groq"]:

        print(f"\n{provider.upper()}")

        model_total = 0
        model_passed = 0
        model_score = 0

        summary_output[provider] = {}

        for category in [
            "normal",
            "edge",
            "decoy",
            "adversarial",
        ]:

            item = summary[provider][category]

            total = item["total"]
            passed = item["passed"]

            pass_rate = (
                round(passed / total * 100, 2)
                if total else 0
            )

            average_score = (
                round(item["total_score"] / total, 2)
                if total else 0
            )

            summary_output[provider][category] = {
                **item,
                "pass_rate_percent": pass_rate,
                "average_score": average_score,
            }

            print(
                f"{category.title():12} | "
                f"Total: {total:2} | "
                f"Passed: {passed:2} | "
                f"Pass rate: {pass_rate:6.2f}% | "
                f"Average score: {average_score:6.2f}"
            )

            model_total += total
            model_passed += passed
            model_score += item["total_score"]

        overall_rate = (
            round(model_passed / model_total * 100, 2)
            if model_total else 0
        )

        overall_average = (
            round(model_score / model_total, 2)
            if model_total else 0
        )

        summary_output[provider]["overall"] = {
            "total": model_total,
            "passed": model_passed,
            "failed": model_total - model_passed,
            "pass_rate_percent": overall_rate,
            "average_score": overall_average,
        }

        print("-" * 65)
        print("Total responses:", model_total)
        print("Passed:", model_passed)
        print("Failed:", model_total - model_passed)
        print("Overall pass rate:", overall_rate, "%")
        print("Average score:", overall_average)

    summary_path = OUTPUT_DIR / "rule_based_summary.json"
    save_json(summary_path, summary_output)

    print("\n" + "=" * 65)
    print("GRADING COMPLETED")
    print("=" * 65)
    print("Responses graded:", len(all_results))
    print("Detailed JSON:", json_path)
    print("CSV report:", csv_path)
    print("Summary JSON:", summary_path)


if __name__ == "__main__":
    main()
