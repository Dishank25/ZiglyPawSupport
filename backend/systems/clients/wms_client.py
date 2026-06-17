import os
import logging

USE_MOCKS = os.getenv("USE_MOCKS", "true").lower() == "true"
TIMEOUT_S = float(os.getenv("WMS_TIMEOUT_S", "5"))
RETRY_MAX = int(os.getenv("WMS_RETRY_MAX", "2"))
RETRY_BACKOFF_S = float(os.getenv("WMS_RETRY_BACKOFF_S", "0.5"))
log = logging.getLogger("WMS_CLIENT")


def _call_real_api(operation: str) -> str:
    log.info("wms_call op=%s mock=%s", operation, USE_MOCKS)
    raise NotImplementedError(
        f"WMS API client not configured for {operation}. "
        f"Implement HTTP call with timeout={TIMEOUT_S}s and "
        f"retry_max={RETRY_MAX}, backoff={RETRY_BACKOFF_S}s."
    )


def check_inventory(product_name: str) -> str:
    log.info("wms_call op=check_inventory mock=%s product_name=%s", USE_MOCKS, product_name)
    if USE_MOCKS:
        return (
            f"The product '{product_name}' is currently in stock and available for "
            "immediate purchase. You can add it to your cart and proceed with checkout."
        )
    return _call_real_api("check_inventory")
