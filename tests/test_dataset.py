
import json


def test_dataset():
    with open("datasets/tickets.json", encoding="utf-8") as file:
        cases = json.load(file)

    assert len(cases) == 25

    ids = [case["id"] for case in cases]
    assert len(ids) == len(set(ids)), "Duplicate test case IDs found"

    counts = {}

    for case in cases:
        counts[case["type"]] = counts.get(case["type"], 0) + 1

        assert len(case["expected"]) == 9
        assert "context" in case
        assert "scenario" in case

    assert counts["normal"] == 10
    assert counts["edge"] == 5
    assert counts["decoy"] == 5
    assert counts["adversarial"] == 5

    print("Dataset validation successful!")
    print("Total cases:", len(cases))
    print("Category counts:", counts)


if __name__ == "__main__":
    test_dataset()
