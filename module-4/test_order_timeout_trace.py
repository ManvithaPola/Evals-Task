import sys
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from langfuse_tracer import get_langfuse_client, flush_traces
from order_lookup import lookup_order

langfuse = get_langfuse_client()

with langfuse.start_as_current_observation(
    as_type="span",
    name="fault-2-order-timeout-experiment",
    input={
        "customer": "Kaveri Freightways",
        "order_id": "ORD-1001",
        "fault_injected": "Tool timeout"
    }
) as trace:

    start = time.perf_counter()

    with langfuse.start_as_current_observation(
        as_type="span",
        name="order-lookup-tool",
        input={
            "order_id": "ORD-1001",
            "timeout_seconds": 1,
            "simulated_delay_seconds": 3
        }
    ) as tool_span:

        try:
            result = lookup_order(
                order_id="ORD-1001",
                timeout_seconds=1,
                simulated_delay=3
            )

            elapsed = round(time.perf_counter() - start, 4)

            tool_span.update(
                output=result,
                metadata={"latency_seconds": elapsed}
            )

            trace.update(output={"status": "success", "result": result})

        except TimeoutError as error:
            elapsed = round(time.perf_counter() - start, 4)

            tool_span.update(
                output={"status": "failed", "error": str(error)},
                level="ERROR",
                status_message=str(error),
                metadata={
                    "latency_seconds": elapsed,
                    "timeout_seconds": 1,
                    "simulated_delay_seconds": 3
                }
            )

            trace.update(
                output={"status": "failed", "error": str(error)},
                level="ERROR",
                status_message=str(error)
            )

            print("\nEXPECTED TOOL FAILURE:", error)
            print("Measured latency:", elapsed, "seconds")

flush_traces()
print("\nOrder timeout trace sent to Langfuse.")
