import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app import cache
from app.api.routes import knowledge, meetings, startups
from app.config import FRONTEND_URL
from app.dependencies import limiter
from app.errors import ConfigurationError
from app.logger import logger, setup_logging

VERSION = "2.1.0"

setup_logging()

app = FastAPI(title="Operatium API", description="AI Executive Boardroom backend", version=VERSION)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    started = time.perf_counter()
    try:
        response = await call_next(request)
    except ConfigurationError as e:
        response = JSONResponse({"detail": str(e)}, status_code=503)
    except Exception as e:
        # Handled here, inside the CORS layer, so the browser can read the error.
        logger.error("unhandled_error", path=request.url.path, error=str(e), exc_info=True)
        response = JSONResponse({"detail": "Something went wrong on the server."}, status_code=500)
    logger.info(
        "http_request",
        method=request.method,
        path=request.url.path,
        status_code=response.status_code,
        duration_ms=round((time.perf_counter() - started) * 1000, 2),
    )
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL, "http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(startups.router)
app.include_router(meetings.router)
app.include_router(knowledge.router)


@app.get("/api/health")
@limiter.limit("60/minute")
async def health(request: Request):
    redis_connected = False
    if cache.redis_client:
        try:
            redis_connected = bool(await cache.redis_client.ping())
        except Exception:
            pass
    return {"status": "ok", "service": "Operatium API", "version": VERSION, "redis_connected": redis_connected}


@app.get("/")
async def root():
    return {"message": "Operatium AI Executive Boardroom API"}
