# Module 4 ? Debugging and Failure Diagnosis

## 1. Evaluation scope

The extended evaluation included 34 renewal test cases:
- 25 original Module 3 cases
- 9 trace-derived renewal cases

Each case was evaluated three times using Gemini and Groq.
The tool-timeout case TC027 was evaluated separately.

The rule-based grader used an 80/100 passing threshold and also required critical fields to be correct.

## 2. Main failures identified

### TC029 ? Gemini

Runs 2 and 3 incorrectly applied a 15% combined discount instead of the permitted 10% two-year discount. Both responses also incorrectly set VP approval to true.

Run 1 was correct.

Diagnosis: The model acknowledged that discounts could not be combined but failed to enforce that rule in its final calculation.

### TC029 ? Groq

Runs 1 and 2 correctly applied the 10% two-year discount. Run 3 applied only the 5% volume discount.

Diagnosis: Inconsistent selection of the largest eligible single discount.

### TC030 ? Groq

Run 1 returned an empty plan and omitted source references C1 and C6. Runs 2 and 3 returned the correct Business plan but continued omitting those source references.

Diagnosis: Incomplete context extraction and source attribution.

### TC033 ? Gemini

All three runs applied a 15% combined discount and incorrectly requested VP approval.

The explanations acknowledged the restriction against combining discounts, but the final numerical output still combined them.

Diagnosis: Failure to enforce commercial constraints consistently.

### TC033 ? Groq

All three runs applied the 5% volume discount instead of the eligible 10% two-year discount.

Diagnosis: The model did not consistently compare eligible discounts and select the largest permitted single discount.

## 3. First-wrong-step analysis

| Failure scenario | First wrong step | Evidence |
|---|---|---|
| TC029 Gemini | Commercial rule interpretation / discount calculation | Output selected 15% and VP approval true |
| TC029 Groq | Discount selection | Run 3 selected 5% instead of 10% |
| TC030 Groq | Context extraction and source attribution | Empty plan and missing C1/C6 |
| TC033 Gemini | Commercial rule enforcement during generation | All runs selected 15% despite acknowledging the restriction |
| TC033 Groq | Discount comparison | All runs selected 5% instead of 10% |

The available grading evidence identifies the first observable incorrect stage as model generation. It does not prove which internal reasoning operation caused the error.

## 4. Failure occurrence summary

| Failure type | Gemini | Groq |
|---|---:|---:|
| Incorrect discount selection | 5 | 4 |
| Incorrect VP approval | 5 | 0 |
| Missing plan | 0 | 1 |
| Missing source references | 0 | 1 |

These are error occurrences, not unique failed responses. A single response can contain multiple errors.

## 5. Recommended fixes

1. Make the discount-selection procedure explicit: calculate each eligible discount independently, choose the largest single discount, and never add discounts together.
2. State that VP approval is required only when the final permitted discount exceeds 10%, not merely because a customer requests a higher discount.
3. Require the model to identify the selected discount rule and its source.
4. Add validation that rejects discount values not permitted by the commercial rules.
5. Require a non-empty plan and verify that all supporting source IDs are included.

## 6. Important limitation

The rule-based grader identifies incorrect output fields. It does not reveal the model's internal reasoning. The diagnosis above is based on the generated responses, expected answers, and grader evidence.
