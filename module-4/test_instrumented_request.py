
import sys
import time
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
sys.path.insert(0, str(BASE_DIR / "module-4"))

from langfuse_tracer import get_langfuse_client, flush_traces
from prompt_builder import build_prompt
from models.client import generate_response

langfuse = get_langfuse_client()

with open(BASE_DIR / "datasets" / "tickets.json", encoding="utf-8") as f:
    case = json.load(f)[0]

with langfuse.start_as_current_observation(
    as_type="span",
    name="helpora-single-request-test",
    input={"test_case_id": case["id"], "provider": "gemini"}
) as trace:

    with langfuse.start_as_current_observation(
        as_type="span",
        name="prompt-construction"
    ) as prompt_span:
        start = time.perf_counter()
        prompt = build_prompt(case)
        prompt_span.update(
            input={"test_case_id": case["id"]},
            output={"prompt_length": len(prompt)},
            metadata={"latency_seconds": round(time.perf_counter() - start, 4)}
        )

    with langfuse.start_as_current_observation(
        as_type="generation",
        name="gemini-generation",
        model="gemini-3.5-flash-lite",
        input={"prompt": prompt},
        model_parameters={"temperature": 0.2, "max_tokens": 4096}
    ) as generation:
        start = time.perf_counter()
        result = generate_response("gemini", prompt)
        latency = round(time.perf_counter() - start, 4)

        usage = result.get("usage", {})
        token_usage = {}

        if usage.get("prompt_tokens") is not None:
            token_usage["input"] = usage["prompt_tokens"]
        if usage.get("completion_tokens") is not None:
            token_usage["output"] = usage["completion_tokens"]
        if usage.get("total_tokens") is not None:
            token_usage["total"] = usage["total_tokens"]

        generation.update(
            output={
                "status": result["status"],
                "response": result.get("response"),
                "error": result.get("error")
            },
            usage_details=token_usage or None,
            metadata={"latency_seconds": latency}
        )

    trace.update(
        output={
            "test_case_id": case["id"],
            "status": result["status"]
        }
    )

flush_traces()

print("Test status:", result["status"])
print("Latency:", latency, "seconds")
print("Token usage:", result.get("usage", {}))
print("Test trace sent to Langfuse.")
