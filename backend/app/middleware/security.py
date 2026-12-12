from fastapi import Request
from fastapi.responses import JSONResponse

from app.core.config import get_settings

UNSAFE = {"POST", "PUT", "PATCH", "DELETE"}


def _error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse({"code": code, "message": message}, status_code=status)


async def security_middleware(request: Request, call_next):
    settings = get_settings()
    if request.method in UNSAFE and request.url.path.startswith("/api/"):
        # A custom header cannot be sent cross-site without passing CORS (CSRF protection).
        if request.headers.get("x-requested-with") != "mk-hotel":
            return _error(403, "csrf", "Request blocked.")
        length = request.headers.get("content-length")
        if length and length.isdigit() and int(length) > settings.max_body_bytes:
            return _error(413, "too_large", "Request is too large.")
        if len(await request.body()) > settings.max_body_bytes:
            return _error(413, "too_large", "Request is too large.")
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "same-origin"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response
