from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import init_db
from app.logging import configure_logging, get_logger
from app.routes import calls, campaigns, candidates, health, webhooks

configure_logging()
log = get_logger("main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    log.info("app.startup", database_url=settings.database_url)
    yield
    log.info("app.shutdown")


app = FastAPI(
    title="prescreen-ai",
    description="AI recruiter-screen backend — see design_doc.md",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    log.error("unhandled_exception", path=request.url.path, error=str(exc))
    return JSONResponse(
        status_code=500,
        content={"error": {"code": "internal_error", "message": "internal server error"}},
    )


app.include_router(health.router, prefix="/api")
app.include_router(campaigns.router, prefix="/api")
app.include_router(candidates.router, prefix="/api")
app.include_router(calls.router, prefix="/api")
app.include_router(webhooks.router, prefix="/api")
