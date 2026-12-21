from fastapi import HTTPException


def api_problem(status_code: int, code: str, detail: str) -> HTTPException:
    """Return an HTTPException carrying a stable machine-readable problem code."""
    error = HTTPException(status_code=status_code, detail=detail)
    error.code = code
    return error
