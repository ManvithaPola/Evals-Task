from pathlib import Path

POLICY_DIR = Path(__file__).resolve().parent / "knowledge" / "policies"


def lookup_policy(use_outdated=False):
    """
    Retrieve the renewal discount policy.

    use_outdated=False: retrieve the current policy.
    use_outdated=True: deliberately retrieve the outdated policy.
    """
    filename = "outdated_policy.md" if use_outdated else "current_policy.md"
    policy_path = POLICY_DIR / filename

    if not policy_path.exists():
        return {
            "status": "error",
            "document": None,
            "error": f"Policy document not found: {filename}"
        }

    content = policy_path.read_text(encoding="utf-8")

    return {
        "status": "success",
        "document_name": filename,
        "document": content
    }


if __name__ == "__main__":
    result = lookup_policy(use_outdated=True)
    print("Retrieved document:", result.get("document_name"))
    print("Status:", result["status"])
    print("\nDocument content:\n")
    print(result.get("document"))
