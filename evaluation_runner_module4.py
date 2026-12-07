
import json
import time
import sys
from pathlib import Path

from prompt_builder import build_prompt
from models.client import generate_response

# Make module-4 accessible
BASE_DIR = Path(__file__).resolve().parent
MODULE4_DIR = BASE_DIR / "module-4"
sys.path.insert(0, str(MODULE4_DIR))

from langfuse_tracer import get_langfuse_client, flush_traces

langfuse = get_langfuse_client()

DATASET_PATH = MODULE4_DIR / "datasets" / "extended_tickets.json"

PROVIDERS = ["gemini", "groq"]

RUNS_PER_CASE = 3

OUTPUT_DIR = MODULE4_DIR / "results" / "extended_evaluation"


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

    # Dataset loading span
    with langfuse.start_as_current_observation(
        as_type="span",
        name="dataset-loading"
    ) as dataset_span:

        start = time.perf_counter()

        try:
            cases = load_dataset()

            dataset_span.update(
                input={"dataset": str(DATASET_PATH)},
                output={"number_of_cases": len(cases)},
                metadata={
                    "latency_seconds": round(
                        time.perf_counter() - start, 4
                    )
                }
            )

        except Exception as error:
            dataset_span.update(
                level="ERROR",
                status_message=str(error)
            )
            raise

    total_runs = len(cases) * len(PROVIDERS) * RUNS_PER_CASE
    completed = 0
    successful = 0
    failed = 0

    print("=" * 65)
    print("HELPORA MODULE 4 EXTENDED EVALUATION RUNNER")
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

            for run_number in range(1, RUNS_PER_CASE + 1):

                completed += 1

                print("\n" + "-" * 55)
                print(
                    f"[{completed}/{total_runs}] "
                    f"{provider.upper()} | {case_id} | "
                    f"Run {run_number}"
                )

                # One parent trace per model response
                with langfuse.start_as_current_observation(
                    as_type="span",
                    name="helpora-evaluation-request",
                    input={
                        "test_case_id": case_id,
                        "provider": provider,
                        "run_number": run_number,
                        "scenario": case["scenario"]
                    },
                    metadata={
                        "category": case["type"],
                        "retry_count": 0,
                        "source_trace_id": case.get("source_trace_id"),
                        "failure_type": case.get("failure_type"),
                        "source_workflow": case.get("source_workflow"),
                        "evaluation_track": case.get("evaluation_track")
                    }
                ) as trace:

                    # Step 1: Prompt construction
                    prompt_start = time.perf_counter()

                    try:
                        with langfuse.start_as_current_observation(
                            as_type="span",
                            name="prompt-construction",
                            input={
                                "test_case_id": case_id,
                                "customer_context": case["context"]
                            }
                        ) as prompt_span:

                            prompt = build_prompt(case)

                            prompt_latency = (
                                time.perf_counter() - prompt_start
                            )

                            prompt_span.update(
                                output={
                                    "prompt": prompt,
                                    "prompt_length": len(prompt)
                                },
                                metadata={
                                    "latency_seconds": round(
                                        prompt_latency, 4
                                    )
                                }
                            )

                    except Exception as error:
                        trace.update(
                            level="ERROR",
                            status_message=str(error)
                        )
                        raise

                    # Step 2: Model generation
                    model_start = time.perf_counter()

                    with langfuse.start_as_current_observation(
                        as_type="generation",
                        name=f"{provider}-generation",
                        input={
                            "prompt": prompt
                        },
                        model=(
                            "gemini-3.5-flash-lite"
                            if provider == "gemini"
                            else "openai/gpt-oss-20b"
                        ),
                        model_parameters={
                            "temperature": 0.2,
                            "max_tokens": 4096
                        }
                    ) as generation:

                        result = generate_response(provider, prompt)

                        model_latency = (
                            time.perf_counter() - model_start
                        )

                        usage = result.get("usage", {})

                        # Map provider usage into Langfuse usage fields
                        usage_details = {}

                        if usage:
                            if usage.get("prompt_tokens") is not None:
                                usage_details["input"] = usage["prompt_tokens"]

                            if usage.get("completion_tokens") is not None:
                                usage_details["output"] = usage["completion_tokens"]

                            if usage.get("total_tokens") is not None:
                                usage_details["total"] = usage["total_tokens"]

                        generation_metadata = {
                            "provider": provider,
                            "latency_seconds": round(
                                model_latency, 4
                            ),
                            "retry_count": 0,
                            "cost_status": (
                                "Not returned by provider; "
                                "cost inference depends on model pricing configuration"
                            )
                        }

                        if result["status"] == "failed":

                            generation.update(
                                output={
                                    "status": "failed",
                                    "error": result.get("error")
                                },
                                level="ERROR",
                                status_message=result.get("error"),
                                metadata=generation_metadata
                            )

                            failed += 1

                        else:

                            generation.update(
                                output={
                                    "status": "success",
                                    "response": result.get("response")
                                },
                                usage_details=usage_details or None,
                                metadata=generation_metadata
                            )

                            successful += 1

                    # Step 3: Result processing
                    with langfuse.start_as_current_observation(
                        as_type="span",
                        name="result-processing",
                        input={
                            "test_case_id": case_id,
                            "provider": provider,
                            "model_status": result["status"]
                        }
                    ) as processing_span:

                        record = {
                            "test_case_id": case_id,
                            "category": case["type"],
                            "scenario": case["scenario"],
                            "provider": provider,
                            "model": result.get("model"),
                            "run_number": run_number,
                            "status": result["status"],
                            "response": result.get("response"),
                            "usage": usage,
                            "source_trace_id": case.get("source_trace_id"),
                            "failure_type": case.get("failure_type"),
                            "source_workflow": case.get("source_workflow"),
                            "evaluation_track": case.get("evaluation_track")
                        }

                        if result["status"] == "failed":
                            record["error"] = result.get("error")

                        processing_span.update(
                            output={
                                "status": record["status"],
                                "usage": usage
                            }
                        )

                    # Step 4: Save result
                    save_start = time.perf_counter()

                    with langfuse.start_as_current_observation(
                        as_type="span",
                        name="save-evaluation-result",
                        input={
                            "provider": provider,
                            "test_case_id": case_id,
                            "run_number": run_number
                        }
                    ) as save_span:

                        try:
                            saved_path = save_result(
                                provider,
                                case_id,
                                run_number,
                                record
                            )

                            save_span.update(
                                output={
                                    "saved_path": str(saved_path),
                                    "status": "saved"
                                },
                                metadata={
                                    "latency_seconds": round(
                                        time.perf_counter() - save_start,
                                        4
                                    )
                                }
                            )

                        except Exception as error:
                            save_span.update(
                                level="ERROR",
                                status_message=str(error)
                            )
                            trace.update(
                                level="ERROR",
                                status_message=str(error)
                            )
                            raise

                    # Update parent trace
                    trace.update(
                        output={
                            "test_case_id": case_id,
                            "provider": provider,
                            "status": result["status"],
                            "saved_path": str(saved_path)
                        }
                    )

                print("Status:", result["status"].upper())
                print("Saved:", saved_path)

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

    # Send all pending traces to Langfuse
    flush_traces()

    print("Langfuse traces flushed successfully.")


if __name__ == "__main__":
    run_evaluation()
