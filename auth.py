"""Token check for the X-Token header, written as a FastAPI dependency."""

import os
import secrets
from typing import Annotated

from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader

DEFAULT_TOKEN = "secret-token-123"

# auto_error=False: a missing header arrives as None, so a missing token and a
# wrong token are both answered by verify_token below.
token_header = APIKeyHeader(name="X-Token", auto_error=False)


def verify_token(token: Annotated[str | None, Security(token_header)]) -> None:
    """Stop the request with 401 unless X-Token holds the expected token."""
    expected = os.getenv("API_TOKEN", DEFAULT_TOKEN)
    # compare_digest takes the same time wherever the first difference is. It
    # refuses non-ASCII text, so both values are compared as bytes.
    if token is None or not secrets.compare_digest(token.encode(), expected.encode()):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid X-Token header",
        )
