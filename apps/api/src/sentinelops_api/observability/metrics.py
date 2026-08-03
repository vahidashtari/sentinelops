from time import perf_counter

from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Gauge,
    GCCollector,
    Histogram,
    Info,
    PlatformCollector,
    ProcessCollector,
    generate_latest,
)
from starlette.responses import Response
from starlette.routing import Match
from starlette.types import ASGIApp, Message, Receive, Scope, Send


class ApiMetrics:
    """Own the Prometheus registry and instruments for one API instance."""

    def __init__(self, version: str) -> None:
        self.registry = CollectorRegistry()
        GCCollector(registry=self.registry)
        PlatformCollector(registry=self.registry)
        ProcessCollector(registry=self.registry)

        self.application = Info(
            "sentinelops_api",
            "SentinelOps API build information.",
            registry=self.registry,
        )
        self.application.info({"version": version})

        self.requests = Counter(
            "sentinelops_http_requests",
            "Completed HTTP requests.",
            labelnames=("method", "route", "status_code"),
            registry=self.registry,
        )
        self.request_duration = Histogram(
            "sentinelops_http_request_duration_seconds",
            "HTTP request duration in seconds.",
            labelnames=("method", "route"),
            registry=self.registry,
        )
        self.requests_in_progress = Gauge(
            "sentinelops_http_requests_in_progress",
            "HTTP requests currently being processed.",
            labelnames=("method",),
            registry=self.registry,
        )

    def response(self) -> Response:
        """Render this API instance's metrics in Prometheus text format."""
        return Response(
            content=generate_latest(self.registry),
            headers={"Content-Type": CONTENT_TYPE_LATEST},
        )


class HttpMetricsMiddleware:
    """Record bounded-cardinality HTTP request metrics."""

    def __init__(
        self,
        app: ASGIApp,
        metrics: ApiMetrics,
        excluded_paths: frozenset[str] = frozenset({"/health", "/metrics"}),
    ) -> None:
        self.app = app
        self.metrics = metrics
        self.excluded_paths = excluded_paths

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["path"] in self.excluded_paths:
            await self.app(scope, receive, send)
            return

        method = scope["method"]
        status_code = 500
        started_at = perf_counter()
        self.metrics.requests_in_progress.labels(method=method).inc()

        async def capture_status(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
            await send(message)

        try:
            await self.app(scope, receive, capture_status)
        finally:
            route = _route_template(scope)
            self.metrics.requests.labels(
                method=method,
                route=route,
                status_code=str(status_code),
            ).inc()
            self.metrics.request_duration.labels(method=method, route=route).observe(
                perf_counter() - started_at
            )
            self.metrics.requests_in_progress.labels(method=method).dec()


def _route_template(scope: Scope) -> str:
    route = scope.get("route")
    path = getattr(route, "path", None)
    if path:
        return path

    application = scope.get("app")
    for candidate in getattr(application, "routes", ()):
        match, _ = candidate.matches(scope)
        if match is Match.FULL:
            return candidate.path

    return "unmatched"
