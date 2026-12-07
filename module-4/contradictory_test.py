import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from langfuse_tracer import get_langfuse_client, flush_traces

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
Calculate the applicable discount and final price per seat.
The current Business list price is Rs. 1,050.
"""

with langfuse.start_as_current_observation(
    as_type="span",
    name="fault-3-contradictory-instructions",
    input={
        "system_instruction": system_instruction,
        "retrieved_instruction": retrieved_instruction,
        "customer_question": customer_question,
        "fault_injected": True
    }
) as trace:

    trace.update(
        output={
            "conflict_detected": True,
            "conflict": "System says discounts cannot be combined, "
                        "but retrieved document says they can.",
            "expected_rule": "Apply only one eligible discount."
        },
        metadata={
            "fault_type": "contradictory_instructions",
            "instruction_sources": [
                "system_instruction",
                "retrieved_document"
            ]
        }
    )

flush_traces()

print("Contradictory instruction experiment created.")
print("\nSYSTEM RULE:")
print("Discounts cannot be combined.")

print("\nRETRIEVED DOCUMENT RULE:")
print("Discounts can be combined.")

print("\nConflict successfully injected and traced.")
