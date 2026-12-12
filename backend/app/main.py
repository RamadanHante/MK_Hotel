import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.api import admin, auth, foods, orders, ws
from app.core.config import BACKEND_DIR, get_settings
from app.core.errors import AppError
from app.middleware.security import security_middleware

log = logging.getLogger("mkhotel")


def _json(status: int, code: str, message: str, **extra) -> JSONResponse:
    return JSONResponse({"code": code, "message": message, **extra}, status_code=status)


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="MK Hotel Ordering API", version="1.0.0",
                  docs_url="/api/docs", openapi_url="/api/openapi.json", redoc_url=None)
    app.middleware("http")(security_middleware)
    app.add_middleware(CORSMiddleware, allow_origins=settings.origins, allow_credentials=True,
                       allow_methods=["GET", "POST", "PUT", "DELETE"],
                       allow_headers=["Content-Type", "Idempotency-Key", "X-Requested-With"])

    @app.exception_handler(AppError)
    def app_error(_: Request, exc: AppError):
        return _json(exc.status, exc.code, exc.message, **exc.extra)

    @app.exception_handler(RequestValidationError)
    def invalid(_: Request, exc: RequestValidationError):
        fields = sorted({str(e["loc"][-1]) for e in exc.errors()})
        return _json(422, "invalid_input", f"Please check: {', '.join(fields)}.")

    @app.exception_handler(SQLAlchemyError)
    def database_error(_: Request, exc: SQLAlchemyError):
        log.error("Database error", exc_info=exc)
        return _json(503, "database_error", "The database is unavailable. Nothing was saved. Try again.")

    for module in (auth, foods, orders, admin, ws):
        app.include_router(module.router)

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    if settings.frontend_dist:
        dist = Path(settings.frontend_dist)
        dist = (dist if dist.is_absolute() else BACKEND_DIR / dist).resolve()

        @app.get("/{path:path}", include_in_schema=False)
        def spa(path: str):
            if path.startswith("api/"):
                return _json(404, "not_found", "Not found.")
            file = (dist / path).resolve()
            if file.is_file() and file.is_relative_to(dist):
                return FileResponse(file)
            return FileResponse(dist / "index.html", headers={"Cache-Control": "no-cache"})

    return app


app = create_app()
