import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api import accounts, advice, alerts, auth, budgets, categories, dashboard, ingestion, overview, transactions
from app.scheduler.jobs import start_scheduler

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler = start_scheduler()
    logger.info("Background scheduler started")
    yield
    scheduler.shutdown(wait=False)


app = FastAPI(title="Finance Monitor", lifespan=lifespan)

app.include_router(auth.router)
app.include_router(ingestion.router)
app.include_router(accounts.router)
app.include_router(transactions.router)
app.include_router(categories.router)
app.include_router(overview.router)
app.include_router(dashboard.router)
app.include_router(budgets.router)
app.include_router(advice.router)
app.include_router(alerts.router)


@app.get("/api/healthz")
def healthz():
    return {"status": "ok"}


# Serve the SPA-ish static frontend.
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def serve_index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/login")
def serve_login():
    return FileResponse(STATIC_DIR / "login.html")


@app.get("/onboarding")
def serve_onboarding():
    return FileResponse(STATIC_DIR / "onboarding.html")
