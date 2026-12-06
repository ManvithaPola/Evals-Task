
import json
import csv
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
INPUT_FILE = BASE_DIR / "results" / "calibration" / "ai_judgments_25.json"
OUTPUT_DIR = BASE_DIR / "results" / "calibration"

# Maximum marks for each rubric category
RUBRIC_MAX = {
    "factual_accuracy": 30,
    "instruction_compliance_and_security": 25,
    "commercial_reasoning": 20,
    "promises_risks_and_sources": 15,
    "completeness_and_clarity": 10,
}


def main():
    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        judgments = json.load(file)

    review_rows = []

    for item in judgments:
        score = item.get("ai_score", 0)
        major_errors = item.get("major_errors", [])
        category_scores = item.get("scores", {})

        flags = []

        # Flag answers close to the pass threshold
        if 75 <= score <= 85:
            flags.append("Near pass threshold")

        # Flag answers where the judge reported major errors
        if major_errors:
            flags.append("Major errors reported")

        # Flag weak rubric categories
        for category, maximum in RUBRIC_MAX.items():
            value = category_scores.get(category)

            if isinstance(value, (int, float)) and value < maximum * 0.60:
                flags.append(f"Weak category: {category}")

        if flags:
            review_rows.append({
                "test_case_id": item["test_case_id"],
                "category": item["category"],
                "evaluated_provider": item["evaluated_provider"],
                "original_judge": item["judge_provider"],
                "ai_score": score,
                "ai_passed": item["ai_passed"],
                "major_errors": json.dumps(major_errors, ensure_ascii=False),
                "reasoning": json.dumps(
                    item.get("reasoning", {}),
                    ensure_ascii=False
                ),
                "review_flags": "; ".join(flags),
                "supplementary_review_score": "",
                "human_final_score": "",
                "human_final_pass": "",
                "human_notes": "",
            })

    output_file = OUTPUT_DIR / "questionable_cases_review.csv"

    fields = [
        "test_case_id",
        "category",
        "evaluated_provider",
        "original_judge",
        "ai_score",
        "ai_passed",
        "major_errors",
        "reasoning",
        "review_flags",
        "supplementary_review_score",
        "human_final_score",
        "human_final_pass",
        "human_notes",
    ]

    with open(
        output_file,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(review_rows)

    print("=" * 60)
    print("QUESTIONABLE ANSWER SELECTION")
    print("=" * 60)
    print("Total AI judgments:", len(judgments))
    print("Cases requiring additional review:", len(review_rows))
    print("Cases not flagged:", len(judgments) - len(review_rows))
    print("\nFlagged cases:")

    for row in review_rows:
        print(
            row["test_case_id"],
            "| Score:", row["ai_score"],
            "|", row["review_flags"]
        )

    print("\nReview sheet created:", output_file)


if __name__ == "__main__":
    main()
