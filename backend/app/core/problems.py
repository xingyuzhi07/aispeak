from fastapi import HTTPException


def api_problem(status_code: int, code: str, detail: str, *, extra: dict | None = None) -> HTTPException:
    """Return an HTTPException carrying a stable machine-readable problem code and optional safe fields."""
    error = HTTPException(status_code=status_code, detail=detail)
    error.code = code
    if extra:
        error.extra = dict(extra)
    return error
