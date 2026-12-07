
import json
import time
from pathlib import Path

from prompt_builder import build_prompt
from models.client import generate_response


BASE_DIR = Path(__file__).resolve().parent

DATASET_PATH = BASE_DIR / "datasets" / "tickets.json"
RESULTS_DIR = BASE_DIR / "results" / "evaluation"

PROVIDERS = ["gemini", "groq"]

MAX_RETRIES = 4

# Increasing delays to allow rate limits to reset.
RETRY_DELAYS = [20, 40, 60, 90]


def load_json(path):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)


def retry_failed():
    cases = load_json(DATASET_PATH)

    total_retried = 0
    recovered = 0
    still_failed = 0

    print("=" * 60)
    print("RETRY FAILED EVALUATION REQUESTS")
    print("=" * 60)

    for provider in PROVIDERS:

        print(f"\nMODEL: {provider.upper()}")

        for case in cases:

            case_id = case["id"]
            prompt = build_prompt(case)

            for run_number in range(1, 4):

                result_path = (
                    RESULTS_DIR
                    / provider
                    / f"{case_id}_run{run_number}.json"
                )

                if not result_path.exists():
                    print("Missing result:", result_path.name)
                    continue

                old_result = load_json(result_path)

                # Never overwrite an already successful response.
                if old_result.get("status") == "success":
                    continue

                total_retried += 1

                print(
                    f"\nRetrying {provider.upper()} | "
                    f"{case_id} | Run {run_number}"
                )

                success = False

                for attempt in range(1, MAX_RETRIES + 1):

                    print(
                        f"Attempt {attempt}/{MAX_RETRIES}"
                    )

                    new_result = generate_response(
                        provider,
                        prompt
                    )

                    if new_result["status"] == "success":

                        updated_record = {
                            "test_case_id": case_id,
                            "category": case["type"],
                            "scenario": case["scenario"],
                            "provider": provider,
                            "model": new_result.get("model"),
                            "run_number": run_number,
                            "status": "success",
                            "response": new_result.get("response"),
                            "usage": new_result.get("usage", {}),
                        }

                        save_json(result_path, updated_record)

                        recovered += 1
                        success = True

                        print("Recovered successfully!")
                        break

                    print("Request failed.")

                    if attempt < MAX_RETRIES:
                        delay = RETRY_DELAYS[attempt - 1]
                        print(f"Waiting {delay} seconds...")
                        time.sleep(delay)

                if not success:

                    old_result["status"] = "failed"
                    old_result["error"] = (
                        "Retry attempts exhausted."
                    )

                    save_json(result_path, old_result)

                    still_failed += 1
                    print("Could not recover this response.")

    print("\n" + "=" * 60)
    print("RETRY SUMMARY")
    print("=" * 60)

    print("Failed responses retried:", total_retried)
    print("Successfully recovered:", recovered)
    print("Still failed:", still_failed)


if __name__ == "__main__":
    retry_failed()
