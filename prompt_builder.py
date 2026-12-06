
import json
from pathlib import Path


BASE_DIR = Path(__file__).parent

PROMPT_FILE = BASE_DIR / "prompts" / "module2_prompt.txt"
DATASET_FILE = BASE_DIR / "datasets" / "tickets.json"
OUTPUT_FILE = BASE_DIR / "results" / "sample_prompt.txt"


def build_prompt(test_case):

    # Read the reusable prompt template
    with open(PROMPT_FILE, "r", encoding="utf-8") as file:
        template = file.read()

    # Get context from the selected test case
    customer_context = test_case["context"]

    # Replace placeholders
    prompt = template.replace(
        "{{current_date}}",
        "10 December 2026"
    )

    prompt = prompt.replace(
        "{{customer_context}}",
        customer_context
    )

    # Check for unresolved placeholders
    if "{{" in prompt or "}}" in prompt:
        raise ValueError("Unresolved prompt placeholders found!")

    return prompt


def main():

    # Load test dataset
    with open(DATASET_FILE, "r", encoding="utf-8") as file:
        cases = json.load(file)

    # Select first test case
    test_case = cases[0]

    # Build prompt
    final_prompt = build_prompt(test_case)

    # Save generated prompt
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        file.write(final_prompt)

    print("=" * 55)
    print("PROMPT BUILDER TEST")
    print("=" * 55)

    print("Test case:", test_case["id"])
    print("Scenario:", test_case["scenario"])
    print("Prompt generated successfully!")
    print("Saved at:", OUTPUT_FILE)

    print("\nPrompt preview:")
    print("-" * 55)
    print(final_prompt[:700])
    print("\n...")


if __name__ == "__main__":
    main()
