import logging
import re
from uuid import uuid4
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.api.v1 import auth, health, me, questions, sessions, uploads, reports, realtime
from arq import ArqRedis
from app.core.config import get_settings

settings = get_settings()
SENSITIVE_QUERY_VALUE = re.compile(r"(?i)(ticket|access_token|token)=[^&\s]+")

def redact_sensitive_text(value: str) -> str:
    return SENSITIVE_QUERY_VALUE.sub(lambda match: f"{match.group(1)}=[REDACTED]", value)

class SensitiveLogFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = redact_sensitive_text(str(record.msg))
        if isinstance(record.args, dict):
            record.args = {key: redact_sensitive_text(value) if isinstance(value, str) else value for key, value in record.args.items()}
        elif record.args:
            record.args = tuple(redact_sensitive_text(value) if isinstance(value, str) else value for value in record.args)
        return True

for logger_name in ("uvicorn.access", "uvicorn.error"):
    logging.getLogger(logger_name).addFilter(SensitiveLogFilter())

app = FastAPI(title="AISpeak API", version="1.0.0", max_body_size=1_000_000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
)
app.include_router(health.router, prefix="/api/v1")
app.include_router(auth.router, prefix="/api/v1")
app.include_router(me.router, prefix="/api/v1")
app.include_router(questions.router, prefix="/api/v1")
app.include_router(sessions.router, prefix="/api/v1")
app.include_router(uploads.router, prefix="/api/v1")
app.include_router(reports.router, prefix="/api/v1")
app.include_router(realtime.router, prefix="/api/v1")
app.include_router(realtime.websocket_router)
app.state.redis = ArqRedis.from_url(settings.redis_url)

@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
    if settings.environment == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response

ERROR_CODES = {
    401: "UNAUTHENTICATED",
    403: "FORBIDDEN",
    400: "RECORDING_INVALID",
    404: "NOT_FOUND",
    409: "SESSION_STATE_CONFLICT",
    429: "RATE_LIMITED",
    503: "UPSTREAM_UNAVAILABLE",
}

@app.exception_handler(HTTPException)
async def http_problem(request: Request, exc: HTTPException) -> JSONResponse:
    code = getattr(exc, "code", None) or ERROR_CODES.get(exc.status_code, "HTTP_ERROR")
    payload = {
        "type": f"https://api.aispeak.example/problems/{code.lower().replace('_', '-')}",
        "title": "Request failed",
        "status": exc.status_code,
        "code": code,
        "detail": str(exc.detail),
        "request_id": request.headers.get("x-request-id", f"req_{uuid4().hex[:16]}"),
        "retryable": exc.status_code >= 500 or exc.status_code == 429,
    }
    extra = getattr(exc, "extra", None)
    if isinstance(extra, dict):
        payload.update(extra)
    return JSONResponse(status_code=exc.status_code, media_type="application/problem+json", content=payload)

@app.exception_handler(RequestValidationError)
async def validation_problem(request: Request, _exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        media_type="application/problem+json",
        content={
            "type": "https://api.aispeak.example/problems/validation-error",
            "title": "Request validation failed",
            "status": 422,
            "code": "VALIDATION_ERROR",
            "detail": "Request parameters or body failed validation",
            "request_id": request.headers.get("x-request-id", f"req_{uuid4().hex[:16]}"),
            "retryable": False,
        },
    )
