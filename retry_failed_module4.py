
import json
import time
import sys
from pathlib import Path

from prompt_builder import build_prompt
from models.client import generate_response

# Make Module 4 accessible
BASE_DIR = Path(__file__).resolve().parent
MODULE4_DIR = BASE_DIR / "module-4"
sys.path.insert(0, str(MODULE4_DIR))

from langfuse_tracer import get_langfuse_client, flush_traces

langfuse = get_langfuse_client()

DATASET_PATH = MODULE4_DIR / "datasets" / "extended_tickets.json"
RESULTS_DIR = MODULE4_DIR / "results" / "extended_evaluation"

PROVIDERS = ["gemini", "groq"]

MAX_RETRIES = 4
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
    print("MODULE 4 EXTENDED EVALUATION RETRY")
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

                # Never overwrite successful responses
                if old_result.get("status") == "success":
                    continue

                total_retried += 1

                print(
                    f"\nRetrying {provider.upper()} | "
                    f"{case_id} | Run {run_number}"
                )

                success = False
                attempts_used = 0

                # One parent observation for this failed request
                with langfuse.start_as_current_observation(
                    as_type="span",
                    name="retry-failed-request",
                    input={
                        "test_case_id": case_id,
                        "provider": provider,
                        "run_number": run_number,
                        "original_error": old_result.get("error")
                    },
                    metadata={
                        "max_retries": MAX_RETRIES,
                        "retry_delays_seconds": RETRY_DELAYS
                    }
                ) as retry_trace:

                    for attempt in range(1, MAX_RETRIES + 1):

                        attempts_used = attempt

                        print(
                            f"Attempt {attempt}/{MAX_RETRIES}"
                        )

                        model_name = (
                            "gemini-3.5-flash-lite"
                            if provider == "gemini"
                            else "openai/gpt-oss-20b"
                        )

                        start = time.perf_counter()

                        with langfuse.start_as_current_observation(
                            as_type="generation",
                            name=f"{provider}-retry-attempt-{attempt}",
                            model=model_name,
                            input={"prompt": prompt},
                            model_parameters={
                                "temperature": 0.2,
                                "max_tokens": 4096
                            }
                        ) as generation:

                            new_result = generate_response(
                                provider,
                                prompt
                            )

                            latency = round(
                                time.perf_counter() - start, 4
                            )

                            usage = new_result.get("usage", {})
                            usage_details = {}

                            if usage.get("prompt_tokens") is not None:
                                usage_details["input"] = usage["prompt_tokens"]

                            if usage.get("completion_tokens") is not None:
                                usage_details["output"] = usage["completion_tokens"]

                            if usage.get("total_tokens") is not None:
                                usage_details["total"] = usage["total_tokens"]

                            if new_result["status"] == "success":

                                generation.update(
                                    output={
                                        "status": "success",
                                        "response": new_result.get("response")
                                    },
                                    usage_details=usage_details or None,
                                    metadata={
                                        "latency_seconds": latency,
                                        "retry_attempt": attempt
                                    }
                                )

                                updated_record = {
                                    "test_case_id": case_id,
                                    "category": case["type"],
                                    "scenario": case["scenario"],
                                    "provider": provider,
                                    "model": new_result.get("model"),
                                    "run_number": run_number,
                                    "status": "success",
                                    "response": new_result.get("response"),
                                    "usage": usage,
                                    "retry_attempts": attempt,
                                    "retry_recovered": True,
                                    "source_trace_id": old_result.get("source_trace_id"),
                                    "failure_type": old_result.get("failure_type"),
                                    "source_workflow": old_result.get("source_workflow"),
                                    "evaluation_track": old_result.get("evaluation_track")
                                }

                                save_json(result_path, updated_record)

                                recovered += 1
                                success = True

                                print("Recovered successfully!")
                                break

                            else:

                                error_message = new_result.get("error")

                                generation.update(
                                    output={
                                        "status": "failed",
                                        "error": error_message
                                    },
                                    level="ERROR",
                                    status_message=str(error_message),
                                    metadata={
                                        "latency_seconds": latency,
                                        "retry_attempt": attempt
                                    }
                                )

                                print("Request failed:", error_message)

                        # Wait before next attempt
                        if attempt < MAX_RETRIES:

                            delay = RETRY_DELAYS[attempt - 1]

                            with langfuse.start_as_current_observation(
                                as_type="span",
                                name="retry-wait",
                                input={
                                    "next_attempt": attempt + 1,
                                    "delay_seconds": delay
                                }
                            ) as wait_span:

                                print(f"Waiting {delay} seconds...")
                                wait_start = time.perf_counter()
                                time.sleep(delay)

                                wait_span.update(
                                    output={"wait_completed": True},
                                    metadata={
                                        "actual_wait_seconds": round(
                                            time.perf_counter() - wait_start,
                                            2
                                        )
                                    }
                                )

                    if success:

                        retry_trace.update(
                            output={
                                "status": "recovered",
                                "attempts_used": attempts_used
                            }
                        )

                    else:

                        old_result["status"] = "failed"
                        old_result["error"] = (
                            "Retry attempts exhausted."
                        )
                        old_result["retry_attempts"] = attempts_used
                        old_result["retry_recovered"] = False

                        save_json(result_path, old_result)

                        still_failed += 1

                        retry_trace.update(
                            output={
                                "status": "still_failed",
                                "attempts_used": attempts_used
                            },
                            level="ERROR",
                            status_message="Retry attempts exhausted."
                        )

                        print("Could not recover this response.")

    print("\n" + "=" * 60)
    print("RETRY SUMMARY")
    print("=" * 60)

    print("Failed responses retried:", total_retried)
    print("Successfully recovered:", recovered)
    print("Still failed:", still_failed)

    flush_traces()

    print("Langfuse retry traces flushed successfully.")


if __name__ == "__main__":
    retry_failed()
