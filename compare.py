
import csv
import json
from pathlib import Path
from statistics import mean

BASE_DIR = Path(__file__).resolve().parent

AI_FILE = BASE_DIR / "results" / "calibration" / "ai_judgments_25.json"
HUMAN_FILE = BASE_DIR / "results" / "calibration" / "human_blind_marking_25.csv"

OUTPUT_DIR = BASE_DIR / "results" / "calibration"

DIMENSIONS = {
    "factual_accuracy": "human_factual_accuracy_30",
    "instruction_compliance_and_security": "human_instruction_security_25",
    "commercial_reasoning": "human_commercial_reasoning_20",
    "promises_risks_and_sources": "human_promises_risks_sources_15",
    "completeness_and_clarity": "human_completeness_10",
}


def load_ai_results():
    with open(AI_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def load_human_results():
    with open(HUMAN_FILE, "r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def calculate_mae(pairs):
    if not pairs:
        return 0

    return round(
        mean(abs(ai - human) for ai, human in pairs),
        2
    )


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    ai_results = load_ai_results()
    human_results = load_human_results()

    ai_lookup = {
        row["test_case_id"]: row
        for row in ai_results
    }

    comparisons = []

    for human in human_results:
        case_id = human["test_case_id"]

        # Only include cases with completed human scores.
        if not human.get("human_total_score", "").strip():
            continue

        if case_id not in ai_lookup:
            print(f"WARNING: No AI judgment found for {case_id}")
            continue

        ai = ai_lookup[case_id]

        ai_score = float(ai["ai_score"])
        human_score = float(human["human_total_score"])

        ai_value = ai["ai_passed"]
        if isinstance(ai_value, bool):
            ai_pass = ai_value
        else:
            ai_pass = str(ai_value).strip().lower() == "true"
        human_pass = human["human_pass"].strip().lower() == "true"

        record = {
            "test_case_id": case_id,
            "category": human["category"],
            "evaluated_provider": human["evaluated_provider"],
            "judge_provider": ai["judge_provider"],
            "ai_score": ai_score,
            "human_score": human_score,
            "score_difference_ai_minus_human": round(
                ai_score - human_score, 2
            ),
            "absolute_error": round(
                abs(ai_score - human_score), 2
            ),
            "ai_passed": ai_pass,
            "human_passed": human_pass,
            "pass_fail_agreement": ai_pass == human_pass,
        }

        for dimension, human_column in DIMENSIONS.items():
            record[f"ai_{dimension}"] = ai["scores"][dimension]
            record[f"human_{dimension}"] = float(
                human[human_column]
            )

        comparisons.append(record)

    if not comparisons:
        print("No completed human reviews found.")
        return

    # Overall score agreement
    score_pairs = [
        (row["ai_score"], row["human_score"])
        for row in comparisons
    ]

    mae = calculate_mae(score_pairs)

    exact_score_agreement = sum(
        row["ai_score"] == row["human_score"]
        for row in comparisons
    )

    # Pass/fail agreement
    agreement_count = sum(
        row["pass_fail_agreement"]
        for row in comparisons
    )

    agreement_percentage = round(
        agreement_count / len(comparisons) * 100, 2
    )

    # Confusion matrix
    true_positive = sum(
        row["ai_passed"] and row["human_passed"]
        for row in comparisons
    )

    true_negative = sum(
        not row["ai_passed"] and not row["human_passed"]
        for row in comparisons
    )

    false_positive = sum(
        row["ai_passed"] and not row["human_passed"]
        for row in comparisons
    )

    false_negative = sum(
        not row["ai_passed"] and row["human_passed"]
        for row in comparisons
    )

    # Dimension-wise comparison
    dimension_results = {}

    for dimension in DIMENSIONS:
        pairs = [
            (
                row[f"ai_{dimension}"],
                row[f"human_{dimension}"]
            )
            for row in comparisons
        ]

        dimension_results[dimension] = {
            "mae": calculate_mae(pairs),
            "average_ai_score": round(
                mean(ai for ai, _ in pairs), 2
            ),
            "average_human_score": round(
                mean(human for _, human in pairs), 2
            ),
        }

    summary = {
        "human_reviewed_cases": len(comparisons),
        "total_ai_judgments_available": len(ai_results),
        "overall_score_mae": mae,
        "exact_score_agreements": exact_score_agreement,
        "pass_fail_agreement_count": agreement_count,
        "pass_fail_agreement_percentage": agreement_percentage,
        "confusion_matrix": {
            "true_positive": true_positive,
            "true_negative": true_negative,
            "false_positive": false_positive,
            "false_negative": false_negative,
        },
        "dimension_analysis": dimension_results,
    }

    # Save detailed comparison CSV
    csv_path = OUTPUT_DIR / "ai_human_comparison.csv"

    with open(
        csv_path, "w", newline="", encoding="utf-8-sig"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(comparisons[0].keys())
        )
        writer.writeheader()
        writer.writerows(comparisons)

    # Save summary JSON
    json_path = OUTPUT_DIR / "ai_human_comparison_summary.json"

    with open(json_path, "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=2)

    # Display results
    print("\n" + "=" * 60)
    print("AI JUDGE VS HUMAN CALIBRATION REPORT")
    print("=" * 60)

    print(f"\nHuman-reviewed cases: {len(comparisons)}")
    print(f"Available AI judgments: {len(ai_results)}")

    print(f"\nOverall MAE: {mae}")
    print(
        f"Exact score agreements: "
        f"{exact_score_agreement}/{len(comparisons)}"
    )

    print(
        f"Pass/fail agreement: "
        f"{agreement_count}/{len(comparisons)} "
        f"({agreement_percentage}%)"
    )

    print("\nCONFUSION MATRIX")
    print(f"True positives:  {true_positive}")
    print(f"True negatives:  {true_negative}")
    print(f"False positives: {false_positive}")
    print(f"False negatives: {false_negative}")

    print("\nDIMENSION-WISE MAE")

    for dimension, result in dimension_results.items():
        print(
            f"{dimension}: "
            f"{result['mae']}"
        )

    print("\nREPORTS SAVED")
    print(csv_path)
    print(json_path)

    print("\nNote: Metrics represent only the human-reviewed sample.")


if __name__ == "__main__":
    main()
