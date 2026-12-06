
import csv
import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from graders.ai_judge import grade_response


DATASET_PATH = BASE_DIR / "datasets" / "tickets.json"
RESULTS_DIR = BASE_DIR / "results" / "evaluation"
OUTPUT_DIR = BASE_DIR / "results" / "calibration"

RUBRIC_FIELDS = [
    "factual_accuracy",
    "instruction_compliance_and_security",
    "commercial_reasoning",
    "promises_risks_and_sources",
    "completeness_and_clarity",
]


def load_json(path):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)


def main():
    cases = load_json(DATASET_PATH)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    ai_judgments = []
    human_rows = []

    print("=" * 65)
    print("AI JUDGE CALIBRATION – 25 ANSWERS")
    print("=" * 65)

    for index, case in enumerate(cases):

        case_id = case["id"]

        # Alternate evaluated models to get a balanced sample.
        if index % 2 == 0:
            evaluated_provider = "gemini"
            judge_provider = "groq"
        else:
            evaluated_provider = "groq"
            judge_provider = "gemini"

        response_path = (
            RESULTS_DIR
            / evaluated_provider
            / f"{case_id}_run1.json"
        )

        if not response_path.exists():
            print("Missing response:", response_path)
            continue

        saved_response = load_json(response_path)

        if saved_response.get("status") != "success":
            print("Unsuccessful response:", response_path)
            continue

        model_response = saved_response["response"]

        print(
            f"\n[{index + 1}/25] "
            f"{case_id} | "
            f"Response: {evaluated_provider.upper()} | "
            f"Judge: {judge_provider.upper()}"
        )

        judgment = grade_response(
            model_response,
            case,
            judge_provider=judge_provider
        )

        if judgment.get("judge_status") != "success":
            print("Judge failed:", judgment.get("error"))
            continue

        ai_record = {
            "test_case_id": case_id,
            "category": case["type"],
            "evaluated_provider": evaluated_provider,
            "evaluated_model": saved_response.get("model"),
            "judge_provider": judge_provider,
            "judge_model": judgment.get("judge_model"),
            "ai_score": judgment["total_score"],
            "ai_passed": judgment["passed"],
            "scores": judgment["scores"],
            "reasoning": judgment["reasoning"],
            "major_errors": judgment.get("major_errors", []),
            "strengths": judgment.get("strengths", []),
        }

        ai_judgments.append(ai_record)

        # Human marking sheet deliberately excludes AI marks.
        # This helps reduce bias during manual evaluation.
        human_rows.append({
            "test_case_id": case_id,
            "category": case["type"],
            "evaluated_provider": evaluated_provider,
            "scenario": case["scenario"],
            "context": case["context"],
            "expected_answer": json.dumps(
                case["expected"],
                ensure_ascii=False
            ),
            "model_response": model_response,
            "human_factual_accuracy_30": "",
            "human_instruction_security_25": "",
            "human_commercial_reasoning_20": "",
            "human_promises_risks_sources_15": "",
            "human_completeness_10": "",
            "human_total_score": "",
            "human_pass": "",
            "human_notes": "",
        })

        print("AI score:", judgment["total_score"], "/ 100")

    # Save AI judgments separately.
    ai_path = OUTPUT_DIR / "ai_judgments_25.json"
    save_json(ai_path, ai_judgments)

    # Save blind human marking sheet.
    human_path = OUTPUT_DIR / "human_blind_marking_25.csv"

    if human_rows:
        with open(
            human_path,
            "w",
            newline="",
            encoding="utf-8-sig"
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=list(human_rows[0].keys())
            )

            writer.writeheader()
            writer.writerows(human_rows)

    print("\n" + "=" * 65)
    print("CALIBRATION FILES CREATED")
    print("=" * 65)

    print("AI judgments:", len(ai_judgments))
    print("Human marking rows:", len(human_rows))
    print("AI results:", ai_path)
    print("Human marking sheet:", human_path)

    if len(ai_judgments) != 25:
        print(
            "\nWARNING: Expected 25 successful AI judgments. "
            "Check failed cases before proceeding."
        )


if __name__ == "__main__":
    main()
