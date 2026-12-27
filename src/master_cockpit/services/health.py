import time
from urllib.error import URLError
from urllib.request import Request, urlopen


def check_endpoint(endpoint: str | None, timeout: float = 2.0) -> dict:
    if not endpoint:
        return {"status": "unknown", "reason": "endpoint_not_configured"}
    started = time.monotonic()
    try:
        request = Request(endpoint, method="GET")
        with urlopen(request, timeout=timeout) as response:
            return {
                "status": "ready" if 200 <= response.status < 400 else "unready",
                "http_status": response.status,
                "latency_ms": round((time.monotonic() - started) * 1000, 2),
            }
    except (OSError, URLError, TimeoutError) as exc:
        return {"status": "unavailable", "error": type(exc).__name__}

