import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError


def _simulate_order_service(order_id, simulated_delay):
    """Simulate an external order management service."""
    time.sleep(simulated_delay)

    return {
        "status": "success",
        "order_id": order_id,
        "order_status": "Processing",
        "message": "Order details retrieved successfully."
    }


def lookup_order(order_id, timeout_seconds=1, simulated_delay=3):
    """
    Execute the order lookup with an enforced caller timeout.
    """
    print(f"Looking up order: {order_id}")
    print(f"Allowed timeout: {timeout_seconds} seconds")
    print(f"Simulated response delay: {simulated_delay} seconds")

    executor = ThreadPoolExecutor(max_workers=1)
    future = executor.submit(
        _simulate_order_service,
        order_id,
        simulated_delay
    )

    try:
        result = future.result(timeout=timeout_seconds)
        executor.shutdown(wait=False)
        return result

    except TimeoutError:
        future.cancel()
        executor.shutdown(wait=False, cancel_futures=True)

        raise TimeoutError(
            f"Order lookup exceeded the {timeout_seconds}-second timeout."
        )

def lookup_order_with_fallback(order_id):
    try:
        result = lookup_order(
            order_id=order_id,
            timeout_seconds=1,
            simulated_delay=3
        )
        return result

    except TimeoutError as error:
        return {
            "status": "fallback",
            "order_id": order_id,
            "order_status": "Unavailable",
            "message": (
                "We couldn't retrieve your order status right now "
                "because the order service is temporarily unavailable. "
                "Please try again shortly."
            ),
            "error": str(error)
        }


if __name__ == "__main__":
    start = time.perf_counter()

    try:
        result = lookup_order(
            order_id="ORD-1001",
            timeout_seconds=1,
            simulated_delay=3
        )
        print(result)

    except TimeoutError as error:
        print("TOOL ERROR:", error)

    print("Caller elapsed time:", round(time.perf_counter() - start, 2), "seconds")