# Fault 2 – Tool Timeout and Recovery

## 1. Objective
Test how Helpora handles an order lookup tool that exceeds its allowed response time and implement a safe fallback.

## 2. Initial fault injection

The simulated order lookup was configured with:
- Order ID: ORD-1001
- Allowed timeout: 1 second
- Simulated response delay: 3 seconds

Initial result:
- Actual execution time: approximately 3 seconds
- Error: TimeoutError
- Result: Failed

## 3. First wrong step

The first failure occurred during order lookup tool execution.

The tool did not return the requested order details within the configured time limit.

Failure classification:
- Failure type: Tool timeout
- First wrong stage: Order lookup
- Impact: Order details unavailable

## 4. Initial Langfuse evidence

Parent trace: fault-2-order-timeout-experiment
Child span: order-lookup-tool

The trace recorded the tool input, timeout configuration, execution latency, and error output.

## 5. Corrective action

The order lookup implementation was updated using concurrent.futures.

The caller now waits only for the configured timeout duration when retrieving the result.

A fallback handler was also added to catch TimeoutError and return a safe customer-facing message instead of leaving the request unanswered.

## 6. Recovery experiment

The recovery experiment used:
- Order ID: ORD-1001
- Timeout: 1 second
- Simulated service delay: 3 seconds

Observed result:
- Final status: fallback
- Order status: Unavailable
- Caller latency: approximately 1.0113 seconds
- Langfuse recovery trace: successfully flushed

Fallback message:

"We couldn't retrieve your order status right now because the order service is temporarily unavailable. Please try again shortly."

The implementation does not invent an order status when the service is unavailable.

## 7. Recovery Langfuse evidence

Parent trace: fault-2-timeout-recovery-experiment
Child span: order-lookup-with-fallback

The trace records the lookup input, fallback output, latency, and whether fallback was used.

## 8. Technical limitation

The caller stops waiting after the timeout, but Python cannot forcibly terminate a thread that is already running.

A production implementation should enforce timeouts at the HTTP client or service layer and manage background work appropriately.

## 9. Conclusion

The timeout fault was successfully reproduced, diagnosed, and handled.

The corrected implementation reduced caller wait time from approximately 3 seconds to approximately 1 second and returned a safe fallback response.

Both the initial failure and the recovery were captured in Langfuse.
