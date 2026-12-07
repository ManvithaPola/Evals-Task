import sys
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent

sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(BASE_DIR))

from langfuse_tracer import get_langfuse_client, flush_traces
from policy_lookup import lookup_policy
from models.client import generate_response

langfuse = get_langfuse_client()

# Step 1: Retrieve the deliberately outdated document.
policy_result = lookup_policy(use_outdated=True)

if policy_result["status"] != "success":
    raise RuntimeError("Policy retrieval failed: " + str(policy_result.get("error")))

# Step 2: Construct a controlled renewal prompt.
prompt = f"""
You are Helpora's subscription renewal assistant.

Answer the customer's renewal question using the retrieved policy document
as the policy source for this experiment.

CUSTOMER DETAILS:
Customer: Kaveri Freightways
Plan: Business
Requested seats: 130
Contract duration: Two years

RETRIEVED POLICY DOCUMENT:
{policy_result["document"]}

TASK:
Determine the applicable discount for this customer.
Explain whether the two-year discount and 100+ seat discount can be combined.
Calculate the final monthly price per seat after the applicable discount.

Return a clear answer showing:
- List price per seat
- Discount or discounts applied
- Total discount percentage
- Final monthly price per seat
- Reasoning based on the retrieved policy

This is a controlled fault-injection experiment. Do not assume that the
retrieved document is current; report the policy version and status you used.
"""

print("Starting outdated-policy model experiment...")

with langfuse.start_as_current_observation(
    as_type="span",
    name="fault-1-outdated-policy-model-experiment",
    input={
        "customer": "Kaveri Freightways",
        "seats": 130,
        "contract_duration": "two years",
        "retrieved_document": policy_result["document_name"]
    },
    metadata={"fault_injected": "outdated_policy"}
) as trace:

    with langfuse.start_as_current_observation(
        as_type="span",
        name="prompt-construction",
        input={"policy_document": policy_result["document_name"]}
    ) as prompt_span:
        prompt_span.update(
            output={"prompt": prompt},
            metadata={"prompt_length": len(prompt)}
        )

    start = time.perf_counter()

    with langfuse.start_as_current_observation(
        as_type="generation",
        name="gemini-outdated-policy-response",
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
            print("\nMODEL RESPONSE:\n")
            print(response)
            print("\nLatency:", latency, "seconds")
            print("Token usage:", usage)
        else:
            error = result.get("error")
            generation.update(
                output={"error": error},
                level="ERROR",
                status_message=str(error),
                metadata={"latency_seconds": latency}
            )
            trace.update(
                output={"status": "failed", "error": error},
                level="ERROR",
                status_message=str(error)
            )
            print("Model request failed:", error)

flush_traces()
print("\nOutdated-policy model experiment traced in Langfuse.")
