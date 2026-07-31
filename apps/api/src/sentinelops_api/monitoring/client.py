import httpx

from sentinelops_api.config import Settings


def create_http_client(settings: Settings) -> httpx.AsyncClient:
    """Create an outbound client with the monitoring safety defaults."""

    timeout = httpx.Timeout(
        settings.health_check_timeout_seconds,
        connect=settings.health_check_connect_timeout_seconds,
    )
    return httpx.AsyncClient(
        timeout=timeout,
        follow_redirects=False,
        trust_env=False,
    )
