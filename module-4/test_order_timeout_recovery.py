import sys
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from langfuse_tracer import get_langfuse_client, flush_traces
from order_lookup import lookup_order_with_fallback

langfuse = get_langfuse_client()

with langfuse.start_as_current_observation(
    as_type="span",
    name="fault-2-timeout-recovery-experiment",
    input={
        "order_id": "ORD-1001",
        "fault_injected": "Tool timeout"
    }
) as trace:

    start = time.perf_counter()

    with langfuse.start_as_current_observation(
        as_type="span",
        name="order-lookup-with-fallback",
        input={
            "order_id": "ORD-1001",
            "timeout_seconds": 1,
            "simulated_delay_seconds": 3
        }
    ) as tool_span:

        result = lookup_order_with_fallback("ORD-1001")
        latency = round(time.perf_counter() - start, 4)

        tool_span.update(
            output=result,
            metadata={
                "latency_seconds": latency,
                "fallback_used": result["status"] == "fallback"
            }
        )

    trace.update(
        output={
            "final_status": result["status"],
            "fallback_used": result["status"] == "fallback",
            "customer_message": result["message"]
        }
    )

    print("\nFINAL RESULT:")
    print(result)
    print("\nCaller latency:", latency, "seconds")

flush_traces()
print("\nTimeout recovery trace sent to Langfuse.")
