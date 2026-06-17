import os
import logging

USE_MOCKS = os.getenv("USE_MOCKS", "true").lower() == "true"
TIMEOUT_S = float(os.getenv("PAYMENTS_TIMEOUT_S", "5"))
RETRY_MAX = int(os.getenv("PAYMENTS_RETRY_MAX", "2"))
RETRY_BACKOFF_S = float(os.getenv("PAYMENTS_RETRY_BACKOFF_S", "0.5"))
log = logging.getLogger("PAYMENTS_CLIENT")


def _call_real_api(operation: str) -> str:
    log.info("payments_call op=%s mock=%s", operation, USE_MOCKS)
    raise NotImplementedError(
        f"Payments API client not configured for {operation}. "
        f"Implement HTTP call with timeout={TIMEOUT_S}s and "
        f"retry_max={RETRY_MAX}, backoff={RETRY_BACKOFF_S}s."
    )


def get_payment_status(order_id: str) -> str:
    log.info("payments_call op=get_payment_status mock=%s order_id=%s", USE_MOCKS, order_id)
    if USE_MOCKS:
        return (
            f"Payment for order {order_id} was successfully processed. If you're "
            "experiencing issues with order confirmation, please contact our support "
            "team with your transaction details."
        )
    return _call_real_api("get_payment_status")
