# Module 4 – Baseline Failure Analysis and Recovery

## 1. Baseline execution

The instrumented evaluation pipeline was executed using the Module 3 test dataset.

- Total requests attempted: 150
- Successful responses: 132
- Failed responses: 18
- Initial API success rate: 88%

## 2. Failure observed

All 18 failed requests came from the Gemini provider.

- Failure type: HTTP 429 – Too Many Requests
- Affected provider: Gemini
- Affected requests: 18
- Groq failures: 0

The available error output confirmed HTTP 429 responses. The exact provider-side quota reason was not captured, so it cannot be determined from the available logs.

## 3. Root-cause diagnosis

The first observed failure occurred during the model API invocation stage.

The request did not produce a model response because the provider returned an HTTP 429 error.

This was an API availability/rate-limit failure, rather than an answer-quality or prompt-construction failure.

## 4. Corrective action

A retry mechanism was instrumented with Langfuse.

The retry mechanism:
- Skips requests that already succeeded.
- Retries failed requests up to four times.
- Uses increasing wait intervals between attempts.
- Records retry attempts, latency, token usage, errors, and wait periods in Langfuse.
- Updates the corresponding result file when a request is recovered.

The original failed result files were preserved in `module-4/traces/baseline_failures/`.

## 5. Recovery results

- Failed responses retried: 18
- Successfully recovered: 18
- Still failed: 0
- Gemini results verified: 75
- Gemini successful results after retry: 75
- Gemini requests recovered by retry: 18
- Final total successful responses: 150/150
- Final API success rate: 100%

## 6. Before-and-after comparison

| Metric | Before retry | After retry |
|---|---:|---:|
| Total requests | 150 | 150 |
| Successful responses | 132 | 150 |
| Failed responses | 18 | 0 |
| API success rate | 88% | 100% |

## 7. Evidence and limitations

- Original failed response files are preserved in `traces/baseline_failures/`.
- Retry observations were flushed to Langfuse.
- All 75 Gemini result files were checked locally.
- This comparison measures API response success, not answer-quality evaluation scores.
- The exact quota reason and provider-side rate-limit details were not available in the captured error messages.

## 8. Conclusion

The retry mechanism recovered all 18 failed Gemini requests. The final evaluation result files contain 150 successful model responses and no remaining failed responses.

This establishes a baseline recovery result before proceeding to the three deliberate fault-injection experiments.
