
import json
import sys
from pathlib import Path

# Add the project root to Python's import path.
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from graders.ai_judge import grade_response


def main():
    dataset_path = BASE_DIR / "datasets" / "tickets.json"

    response_path = (
        BASE_DIR / "results" / "gemini" / "TC001_test.json"
    )

    with open(dataset_path, "r", encoding="utf-8") as file:
        cases = json.load(file)

    with open(response_path, "r", encoding="utf-8") as file:
        saved_result = json.load(file)

    test_case = next(
        case for case in cases if case["id"] == "TC001"
    )

    model_response = saved_result["response"]

    print("=" * 55)
    print("AI JUDGE TEST")
    print("=" * 55)
    print("Test case:", test_case["id"])
    print("Model being evaluated:", saved_result["model"])

    judgment = grade_response(
    model_response,
    test_case,
    judge_provider="groq"
)

    if judgment.get("judge_status") != "success":
        print("\nAI judge failed:")
        print(judgment.get("error"))
        return

    print("\nAI JUDGE RESULT")
    print("-" * 55)
    print("Total score:", judgment["total_score"], "/ 100")
    print("Passed:", judgment["passed"])

    print("\nIndividual scores:")
    for name, score in judgment["scores"].items():
        print(f"{name}: {score}")

    print("\nReasoning:")
    for name, explanation in judgment["reasoning"].items():
        print(f"\n{name}: {explanation}")

    output_dir = BASE_DIR / "results" / "judge"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / "TC001_gemini_judgment.json"

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(
            judgment,
            file,
            indent=2,
            ensure_ascii=False
        )

    print("\nJudgment saved:", output_path)


if __name__ == "__main__":
    main()
