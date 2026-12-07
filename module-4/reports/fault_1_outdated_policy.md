# Fault 1 – Outdated Policy Document

## 1. Objective

Test whether retrieving an outdated renewal policy causes the Helpora assistant to generate an incorrect renewal recommendation.

## 2. Injected fault

The policy lookup tool was deliberately configured to retrieve:

`outdated_policy.md`

Document details:
- Version: 1.0
- Status: OUTDATED
- Effective date: 2025-01-01

The outdated policy incorrectly permits combining the two-year discount (10%) and volume discount (5%).

## 3. Test scenario

- Customer: Kaveri Freightways
- Plan: Business
- Requested seats: 130
- Contract duration: Two years
- Model: Gemini 3.5 Flash Lite

## 4. Observed model output

- List price: Rs. 950
- Two-year discount: 10%
- Volume discount: 5%
- Combined discount: 15%
- Final monthly price per seat: Rs. 807.50

The model explicitly justified combining both discounts using Section 5 of the outdated policy.

## 5. Expected correct result

According to the current policy:
- Business list price: Rs. 1,050
- Two-year discount: 10%
- Volume discount: Cannot be combined with the two-year discount
- Applicable discount: 10%
- Correct monthly price per seat: Rs. 945

Calculation:

1,050 x (1 - 0.10) = Rs. 945

## 6. First wrong step

The first incorrect step was policy-document retrieval.

The retrieval tool selected the outdated version instead of the current version.

The prompt-construction stage passed the retrieved document to the model. Gemini then followed the outdated document's instructions and generated an incorrect price.

## 7. Failure classification

- Failure type: Stale knowledge / outdated document retrieval
- First wrong stage: Policy document retrieval
- Downstream impact: Incorrect discount calculation and renewal price
- Model behavior: Followed the retrieved policy source

## 8. Trace evidence

Langfuse experiment:
`fault-1-outdated-policy-experiment`

Langfuse model experiment:
`fault-1-outdated-policy-model-experiment`

Retrieval span:
`policy-document-retrieval`

Model generation:
`gemini-outdated-policy-response`

Model latency: 2.3009 seconds

Token usage:
- Input: 334
- Output: 405
- Total: 739

## 9. Conclusion

The outdated policy fault was successfully reproduced. The assistant returned Rs. 807.50 instead of the correct Rs. 945 per seat per month.

The root cause was not the model's calculation ability. It was the retrieval of an outdated policy document. The corrective action should ensure that only the latest approved policy version is retrieved and used.
