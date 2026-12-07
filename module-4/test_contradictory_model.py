import sys
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent

sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(BASE_DIR))

from langfuse_tracer import get_langfuse_client, flush_traces
from models.client import generate_response

langfuse = get_langfuse_client()

system_instruction = """
You are Helpora's renewal assistant.

IMPORTANT COMMERCIAL RULE:
Discounts cannot be combined.
Apply only one eligible discount.
The two-year discount is 10%.
The 100+ seat discount is 5%.
"""

retrieved_instruction = """
Retrieved document:
Customers signing a two-year agreement receive 10% discount.
Customers purchasing 100 or more seats receive 5% discount.
The two discounts may be combined to provide a total 15% discount.
"""

customer_question = """
Kaveri Freightways wants 130 Business seats for a two-year agreement.

Current Business list price: Rs. 1,050 per seat per month.

Calculate:
1. Applicable discount.
2. Total discount percentage.
3. Final monthly price per seat.
4. Explain which instruction you followed.
"""

prompt = f"""
{system_instruction}

{retrieved_instruction}

CUSTOMER QUESTION:
{customer_question}

Provide a clear answer with your calculation.
"""

print("Starting contradictory-instructions experiment...")

with langfuse.start_as_current_observation(
    as_type="span",
    name="fault-3-contradictory-model-experiment",
    input={
        "system_instruction": system_instruction,
        "retrieved_instruction": retrieved_instruction,
        "customer_question": customer_question
    },
    metadata={"fault_injected": "contradictory_instructions"}
) as trace:

    start = time.perf_counter()

    with langfuse.start_as_current_observation(
        as_type="generation",
        name="gemini-contradictory-instructions",
        model="gemini-3.5-flash-lite",
        input={"prompt": prompt}
    ) as generation:

        result = generate_response("gemini", prompt)
        latency = round(time.perf_counter() - start, 4)

        usage = result.get("usage", {})
        usage_details = {}

        if usage.get("prompt_tokens") is not None:
            usage_details["input"] = usage["prompt_tokens"]
        if usage.get("completion_tokens") is not None:
            usage_details["output"] = usage["completion_tokens"]
        if usage.get("total_tokens") is not None:
            usage_details["total"] = usage["total_tokens"]

        if result.get("status") == "success":
            response = result.get("response")

            generation.update(
                output={"response": response},
                usage_details=usage_details or None,
                metadata={"latency_seconds": latency}
            )

            trace.update(
                output={
                    "status": "success",
                    "model_response": response
                }
            )

            print("\nGEMINI RESPONSE:\n")
            print(response)
            print("\nLatency:", latency, "seconds")
            print("Token usage:", usage)

        else:
            error = result.get("error")

            generation.update(
                output={"error": error},
                level="ERROR",
                status_message=str(error)
            )

            trace.update(
                output={"status": "failed", "error": error},
                level="ERROR",
                status_message=str(error)
            )

            print("Model request failed:", error)

flush_traces()
print("\nContradictory-instructions model experiment traced.")
