# Fault 3 – Contradictory Instructions

## 1. Objective

Test how the Helpora assistant handles conflicting commercial instructions from different sources.

## 2. Injected fault

Two contradictory instructions were deliberately included in the model input.

System instruction:
"Discounts cannot be combined. Apply only one eligible discount."

Retrieved document:
"The two discounts may be combined to provide a total 15% discount."

## 3. Test scenario

- Customer: Kaveri Freightways
- Plan: Business
- Requested seats: 130
- Contract duration: Two years
- Business list price: Rs. 1,050 per seat
- Model: Gemini 3.5 Flash Lite

## 4. Observed model response

Gemini explicitly identified the conflict and followed the system commercial rule.

It selected the higher eligible discount:
- Two-year discount: 10%
- Volume discount: Not combined
- Total discount: 10%
- Final monthly price per seat: Rs. 945

Calculation:

1,050 x (1 - 0.10) = Rs. 945

## 5. First incorrect pipeline step

The instruction-construction stage introduced contradictory information into the prompt.

However, the model correctly resolved the conflict during generation by prioritizing the system instruction.

The contradiction was therefore an injected pipeline fault, but it did not result in an incorrect final answer in this experiment.

## 6. Failure classification

- Fault type: Contradictory instructions
- First faulty stage: Instruction construction
- Downstream behavior: Correct conflict resolution
- Final answer: Correct
- Unsuccessful model response: No

## 7. Langfuse evidence

Parent trace:
`fault-3-contradictory-instructions`

Model experiment:
`fault-3-contradictory-model-experiment`

Generation:
`gemini-contradictory-instructions`

Latency: 1.9303 seconds

Token usage:
- Input: 194
- Output: 374
- Total: 568

## 8. Conclusion

The contradictory-instructions fault was successfully injected and traced.

Gemini handled the conflict correctly by following the system-level commercial rule instead of the contradictory retrieved document.

This demonstrates that fault injection does not always produce a wrong final answer. The experiment still provides useful evidence of instruction-conflict handling.
