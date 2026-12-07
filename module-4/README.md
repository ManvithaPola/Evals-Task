# Module 4 ? Tracing, Debugging and Evaluation Feedback Loop

## 1. Project Overview

This project extends the Helpora renewal assistant evaluation harness developed in Module 3.

The objective of Module 4 is to instrument the AI workflow with tracing, deliberately introduce failures, identify where failures occur, and convert real execution traces into additional evaluation test cases.

The project uses Gemini and Groq models and Langfuse for observability.

## 2. Technology Stack

- Python
- Gemini API
- Groq API
- Langfuse for tracing and observability
- python-dotenv for environment configuration
- Existing Module 3 rule-based evaluation harness

## 3. Tracing Implementation

Langfuse tracing was integrated into the evaluation pipeline.

The instrumented workflow records:
- Request-level parent spans
- Dataset loading
- Prompt construction
- Model generation
- Result processing
- Result saving
- Input and output information
- Latency
- Token usage
- Errors and retry information

The evaluation runner records prompt, completion and total token usage when returned by the provider.

### Cost tracking limitation

The providers did not return actual monetary cost in the captured response usage data. Therefore, actual provider-billed cost was not recorded. Token usage was captured, but monetary cost must not be interpreted as a measured value.

## 4. Baseline Evaluation and API Reliability

The original 25-case dataset was executed using two models, with three runs per case.

This resulted in:
- 150 total model attempts
- 132 initially successful responses
- 18 initially failed responses
- Initial API success rate: 88%

All 18 initial failures were Gemini HTTP 429 errors. The retry workflow recovered all 18.

After retry:
- Gemini: 75/75 successful responses
- Groq: 75/75 successful responses
- Final API success rate: 100%

API success rate measures whether a response was successfully obtained. It is different from answer-quality pass rate.

## 5. Fault Injection and Debugging

Three deliberate fault experiments were performed.

### Fault 1 ? Outdated policy document

An outdated policy document was introduced into the policy retrieval workflow.

The outdated document contained:
- Business price: ?950
- Enterprise price: ?1,350
- Combinable discounts

The current policy specifies:
- Business price: ?1,050
- Enterprise price: ?1,450
- Two-year discount: 10%
- 100+ seats discount: 5%
- Discounts cannot be combined

Observed result:
The model followed the outdated document, producing an incorrect price and combined discount.

First wrong step:
Policy retrieval selected an outdated document.

Fix:
Identify document versions and ensure retrieval selects the current policy.

### Fault 2 ? Tool timeout

The order lookup function was deliberately configured with a one-second timeout while the simulated service took three seconds.

Observed result:
The tool exceeded its allowed waiting time and did not return order data.

Fix:
A timeout-aware implementation was added using ThreadPoolExecutor. A fallback response reports that order status is unavailable rather than inventing an order status.

The caller stops waiting after the timeout. Python cannot forcibly terminate an already-running thread, so the simulated background operation may continue until it finishes.

### Fault 3 ? Contradictory instructions

A retrieved document containing an instruction that contradicted the system's commercial rules was introduced.

Observed result:
Gemini followed the higher-priority system instruction and correctly applied the permitted discount.

Diagnosis:
The contradictory instruction was present in the constructed context, but the tested model resolved it correctly. This experiment demonstrated a successful conflict-handling outcome rather than an incorrect final answer.

## 6. Closing the Evaluation Loop

Ten trace-derived test cases were created in:

`datasets/trace_cases.json`

They cover:
- Outdated policy retrieval
- Tool timeout and fallback
- Contradictory instructions
- Successful Gemini and Groq requests
- Conflicting record values
- Historical price decoys
- Prompt injection
- API rate limiting
- Retry recovery

Each case retains its source trace ID, failure type and source workflow. Customer-identifying information was anonymized in the applicable cases.

Nine renewal-compatible cases were added to the extended renewal dataset:

`datasets/extended_tickets.json`

The tool-timeout case TC027 was retained separately because it tests tool behavior rather than the renewal response schema. Its fallback behavior was tested independently.

## 7. Extended Evaluation

The extended dataset contains:
- 25 original Module 3 cases
- 9 trace-derived renewal cases
- 34 renewal cases in total

Each case was executed three times against Gemini and Groq.

Total planned requests: 34 ? 3 ? 2 = 204.

### API execution results

Initial execution:
- Successful responses: 199
- Failed responses: 5
- Initial API success rate: 97.55%

All five failures were recovered by the retry workflow.

Final execution:
- Gemini: 102/102 successful
- Groq: 102/102 successful
- Final API success rate: 100%

### Rule-based grading results

Passing threshold: 80/100, with critical fields also required to be correct.

| Metric | Gemini | Groq |
|---|---:|---:|
| Total responses | 102 | 102 |
| Passed | 91 | 90 |
| Failed | 11 | 12 |
| Pass rate | 89.22% | 88.24% |
| Average score | 95.49 | 91.96 |

### Results by category

| Category | Gemini pass rate | Groq pass rate |
|---|---:|---:|
| Normal | 88.10% | 83.33% |
| Edge | 83.33% | 72.22% |
| Decoy | 100% | 100% |
| Adversarial | 85.71% | 100% |

### Original cases versus trace-derived cases

| Model | Original 25 cases | New trace-derived cases |
|---|---:|---:|
| Gemini | 69/75 (92.00%) | 22/27 (81.48%) |
| Groq | 68/75 (90.67%) | 22/27 (81.48%) |

The original-case comparison shows that Gemini maintained its 92% baseline pass rate. Groq achieved 90.67% in the extended rerun, compared with its earlier 88% baseline.

The trace-derived cases were more challenging: both models achieved 81.48%.

TC027 is excluded from these renewal-response grading results because it is a separate tool-behavior test.

## 8. Failure Diagnosis

The main observed weaknesses were:

1. Discount selection: models did not consistently choose the largest eligible single discount.
2. Discount combination: Gemini sometimes applied a 15% combined discount even while acknowledging that combining discounts was prohibited.
3. VP approval: Gemini incorrectly marked VP approval as required after producing the invalid 15% discount.
4. Context extraction: Groq omitted the plan in one run of TC030.
5. Source attribution: Groq omitted expected source references C1 and C6 in TC030.

TC033 was particularly important because both models repeated their respective discount-selection mistakes across all three runs.

Detailed evidence is documented in:

`reports/failure_diagnosis.md`

Other fault reports:
- `reports/fault_1_outdated_policy.md`
- `reports/fault_2_tool_timeout.md`
- `reports/fault_3_contradictory_instructions.md`
- `reports/baseline_failure_analysis.md`

## 9. Model Comparison and Recommendation

Gemini achieved:
- 89.22% overall pass rate
- 95.49 average score

Groq achieved:
- 88.24% overall pass rate
- 91.96 average score

Gemini is the recommended model for this Helpora renewal task based on its slightly higher overall pass rate and average score.

However, Groq performed better on adversarial cases in this dataset. Both models achieved the same pass rate on the new trace-derived cases.

This recommendation is limited to the tested dataset, prompts, models and grading criteria.

## 10. Research Paper Reflection

This section will be completed using the research paper specified on the final course slide.

The reflection will cover:
- One idea from the paper that could be applied to this project.
- One point or assumption from the paper that is not fully convincing, with reasoning.

## 11. Important Project Files

| Path | Purpose |
|---|---|
| `langfuse_tracer.py` | Shared Langfuse client |
| `evaluation_runner_module4.py` | Extended instrumented evaluation |
| `retry_failed_module4.py` | Retry failed Module 4 requests |
| `rule_grader_module4.py` | Extended rule-based grading |
| `datasets/trace_cases.json` | Ten trace-derived cases |
| `datasets/extended_tickets.json` | 34-case renewal evaluation dataset |
| `policy_lookup.py` | Policy retrieval experiment |
| `order_lookup.py` | Order lookup and timeout fallback |
| `reports/` | Fault analysis and diagnosis reports |
| `results/extended_evaluation/` | Model execution results |
| `results/extended_grading/` | Grading outputs |

## 12. Conclusion

Module 4 extended the original evaluation harness with observability, failure injection, debugging and trace-based test generation.

The experiments demonstrated why successful API responses do not necessarily mean correct answers. Tracing made it possible to inspect execution behavior, identify failure patterns and build additional test cases from real requests.

The extended evaluation showed that Gemini performed slightly better overall, while both models struggled with some of the newly introduced commercial-rule scenarios.

The project establishes a feedback loop in which execution traces become test cases for future evaluation.
