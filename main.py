"""Creates the app and registers the router, middleware and error handler."""

import time
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from database import create_table
from routers import records


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Create the database table before the first request is accepted."""
    await create_table()
    yield


app = FastAPI(title="Financial Records API", version="1.0.0", lifespan=lifespan)
app.include_router(records.router)


@app.exception_handler(RequestValidationError)
async def validation_error(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Answer 422 without repeating the rejected value.

    The default handler copies the value into the response. For an amount like
    1e999 (infinity) that cannot be written as JSON and the server answered 500.
    """
    errors = [
        {"loc": error["loc"], "msg": error["msg"], "type": error["type"]}
        for error in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": errors})


@app.middleware("http")
async def log_requests(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    """Print the method, path, status code and time taken of every request."""
    start = time.perf_counter()
    status_code = 500  # stays 500 if the endpoint crashes
    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    finally:
        elapsed_ms = (time.perf_counter() - start) * 1000
        print(
            f"{request.method} {request.url.path} {status_code} {elapsed_ms:.2f} ms",
            flush=True,
        )
