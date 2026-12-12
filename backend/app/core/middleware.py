from collections import defaultdict, deque
import time
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response: Response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Sliding-window in-memory rate limiter for auth, AI, and general API endpoints."""

    def __init__(
        self,
        app,
        auth_limit: int = 30,
        ai_limit: int = 30,
        default_limit: int = 240,
        window_seconds: int = 60,
    ):
        super().__init__(app)
        self.auth_limit = auth_limit
        self.ai_limit = ai_limit
        self.default_limit = default_limit
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def reset(self) -> None:
        self._hits.clear()

    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        if path in ("/health", "/health/ready", "/docs", "/openapi.json", "/redoc"):
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        if path.startswith("/api/auth/login") or path.startswith("/api/auth/register"):
            bucket = f"auth:{client_ip}"
            limit = self.auth_limit
        elif path.startswith("/api/analyst/query"):
            bucket = f"ai:{client_ip}"
            limit = self.ai_limit
        else:
            bucket = f"api:{client_ip}"
            limit = self.default_limit

        now = time.monotonic()
        cutoff = now - self.window_seconds
        q = self._hits[bucket]
        while q and q[0] < cutoff:
            q.popleft()

        if len(q) >= limit:
            retry_after = max(1, int(self.window_seconds - (now - q[0])))
            return JSONResponse(
                status_code=429,
                content={
                    "detail": f"Rate limit exceeded ({limit} requests per {self.window_seconds}s). Please retry shortly."
                },
                headers={"Retry-After": str(retry_after)},
            )

        q.append(now)
        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(limit)
        response.headers["X-RateLimit-Remaining"] = str(max(0, limit - len(q)))
        return response
