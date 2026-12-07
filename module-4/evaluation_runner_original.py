
import json
import time
from pathlib import Path

from prompt_builder import build_prompt
from models.client import generate_response


BASE_DIR = Path(__file__).resolve().parent

DATASET_PATH = BASE_DIR / "datasets" / "tickets.json"

PROVIDERS = ["gemini", "groq"]

RUNS_PER_CASE = 3

OUTPUT_DIR = BASE_DIR / "results" / "evaluation"


def load_dataset():
    with open(DATASET_PATH, "r", encoding="utf-8") as file:
        return json.load(file)


def save_result(provider, case_id, run_number, result):
    """Save each model response separately."""

    provider_dir = OUTPUT_DIR / provider
    provider_dir.mkdir(parents=True, exist_ok=True)

    output_path = (
        provider_dir /
        f"{case_id}_run{run_number}.json"
    )

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(
            result,
            file,
            indent=2,
            ensure_ascii=False
        )

    return output_path


def run_evaluation():
    cases = load_dataset()

    total_runs = len(cases) * len(PROVIDERS) * RUNS_PER_CASE
    completed = 0
    successful = 0
    failed = 0

    print("=" * 65)
    print("HELPORA PROMPT EVALUATION RUNNER")
    print("=" * 65)

    print("Test cases:", len(cases))
    print("Models:", ", ".join(PROVIDERS))
    print("Runs per case:", RUNS_PER_CASE)
    print("Total planned responses:", total_runs)

    print("\nStarting evaluation...\n")

    for provider in PROVIDERS:

        print("\n" + "#" * 65)
        print("MODEL:", provider.upper())
        print("#" * 65)

        for case in cases:

            case_id = case["id"]
            prompt = build_prompt(case)

            for run_number in range(1, RUNS_PER_CASE + 1):

                completed += 1

                print("\n" + "-" * 55)
                print(
                    f"[{completed}/{total_runs}] "
                    f"{provider.upper()} | {case_id} | "
                    f"Run {run_number}"
                )

                result = generate_response(provider, prompt)

                record = {
                    "test_case_id": case_id,
                    "category": case["type"],
                    "scenario": case["scenario"],
                    "provider": provider,
                    "model": result.get("model"),
                    "run_number": run_number,
                    "status": result["status"],
                    "response": result.get("response"),
                    "usage": result.get("usage", {}),
                }

                if result["status"] == "failed":
                    record["error"] = result.get("error")
                    failed += 1
                    print("Status: FAILED")
                else:
                    successful += 1
                    print("Status: SUCCESS")

                saved_path = save_result(
                    provider,
                    case_id,
                    run_number,
                    record
                )

                print("Saved:", saved_path)

                # Small delay between API requests.
                time.sleep(1)

    print("\n" + "=" * 65)
    print("EVALUATION GENERATION COMPLETED")
    print("=" * 65)

    print("Total attempts:", completed)
    print("Successful responses:", successful)
    print("Failed responses:", failed)

    if completed:
        print(
            "API success rate:",
            round(successful / completed * 100, 2),
            "%"
        )

    print("Results folder:", OUTPUT_DIR)


if __name__ == "__main__":
    run_evaluation()
