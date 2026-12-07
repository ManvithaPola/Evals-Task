import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from langfuse_tracer import get_langfuse_client, flush_traces
from policy_lookup import lookup_policy

langfuse = get_langfuse_client()

with langfuse.start_as_current_observation(
    as_type="span",
    name="fault-1-outdated-policy-experiment",
    input={
        "task": "Retrieve the Business Renewal Discount Policy",
        "fault_injected": "Outdated policy document"
    }
) as trace:

    with langfuse.start_as_current_observation(
        as_type="span",
        name="policy-document-retrieval",
        input={"requested_document": "Business Renewal Discount Policy"}
    ) as retrieval:

        result = lookup_policy(use_outdated=True)

        retrieval.update(
            output=result,
            metadata={
                "document_version": "1.0",
                "document_status": "OUTDATED",
                "fault_injected": True
            }
        )

    trace.update(
        output={
            "retrieval_status": result["status"],
            "retrieved_document": result.get("document_name"),
            "fault_detected": "OUTDATED" in result.get("document", "")
        }
    )

flush_traces()
print("Outdated-policy trace sent to Langfuse.")
print("Retrieved:", result.get("document_name"))
print("Document is outdated:", "OUTDATED" in result.get("document", ""))
