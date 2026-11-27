import sys
import os
import logging
import traceback

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from contextlib import asynccontextmanager
from config import settings
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from database import init_db, engine
from routers import (
    auth, users, categories, stores, products, orders, cart,
    delivery, uploads, dashboard, admin, reviews, returns,
    supplier, messages, payments, transporteurs, webhooks,
    debug_routes, shipping_label, payables, kyc, contract, subscription, resale,
)
from routers.dashboard import wallet_router
from routers.payments import callback_router as moncash_callback_router
from sqlmodel import select
from models import Category
from sqlalchemy.orm import sessionmaker
from sqlmodel.ext.asyncio.session import AsyncSession

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

limiter = Limiter(key_func=get_remote_address, default_limits=[])


async def init_default_categories():
    try:
        async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        async with async_session() as session:
            result = await session.exec(select(Category))
            if not result.first():
                logger.info("Creating default categories...")
                default_categories = [
                    {"name": "Électronique",    "slug": "electronique",   "description": "Smartphones, ordinateurs, accessoires tech"},
                    {"name": "Mode",            "slug": "mode",           "description": "Vêtements, chaussures, accessoires"},
                    {"name": "Maison",          "slug": "maison",         "description": "Décoration, meubles, électroménager"},
                    {"name": "Beauté & Santé",  "slug": "beaute-sante",   "description": "Cosmétiques, soins, bien-être"},
                    {"name": "Sports & Loisirs","slug": "sports-loisirs", "description": "Équipements sportifs, jeux, hobbies"},
                    {"name": "Alimentation",    "slug": "alimentation",   "description": "Produits alimentaires, boissons"},
                    {"name": "Services",        "slug": "services",       "description": "Services professionnels et artisanaux"},
                    {"name": "Auto",            "slug": "auto",           "description": "Véhicules, pièces et accessoires auto"},
                    {"name": "Coiffeur",        "slug": "coiffeur",       "description": "Salons de coiffure et soins capillaires"},
                    {"name": "Esthéticienne",   "slug": "estheticienne",  "description": "Soins esthétiques et beauté"},
                    {"name": "Jouets",          "slug": "jouets",         "description": "Jouets et jeux pour enfants"},
                    {"name": "Nettoyeur",       "slug": "nettoyeur",      "description": "Services de nettoyage et entretien"},
                ]
                for cat_data in default_categories:
                    session.add(Category(**cat_data))
                await session.commit()
                logger.info("Default categories created.")
            else:
                logger.info("Categories already exist.")
    except Exception as e:
        logger.error(f"Error initializing categories: {e}")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.info("Starting up OmniCart Backend...")
    await init_db()

    try:
        from migrations.migrate_order_items import run_migrations
        await run_migrations(engine)
    except Exception as mig_error:
        logger.error(f"[Migration] Erreur: {mig_error}", exc_info=True)

    await init_default_categories()

    scheduler = None
    try:
        from apscheduler.schedulers.asyncio import AsyncIOScheduler
        from apscheduler.triggers.interval import IntervalTrigger
        from sqlalchemy.orm import sessionmaker as sm
        from database import engine as _engine
        from sqlmodel.ext.asyncio.session import AsyncSession as ASession
        from jobs.fund_release_job import run_fund_release_job
        from jobs.delivery_alert_job import run_delivery_alert_job
        from jobs.dispute_escalation_job import run_dispute_escalation_job
        from jobs.subscription_job import run_subscription_job

        async def _job_runner(job_fn):
            async_session = sm(_engine, class_=ASession, expire_on_commit=False)
            async with async_session() as session:
                await job_fn(session)

        scheduler = AsyncIOScheduler()
        scheduler.add_job(_job_runner, IntervalTrigger(hours=1), args=[run_fund_release_job],       id="fund_release",       replace_existing=True)
        scheduler.add_job(_job_runner, IntervalTrigger(hours=1), args=[run_delivery_alert_job],     id="delivery_alerts",    replace_existing=True)
        scheduler.add_job(_job_runner, IntervalTrigger(hours=1), args=[run_dispute_escalation_job], id="dispute_escalation", replace_existing=True)
        scheduler.add_job(_job_runner, IntervalTrigger(hours=6), args=[run_subscription_job],       id="subscription_expiry", replace_existing=True)
        scheduler.start()
        logger.info("[Scheduler] Background jobs started.")
    except ImportError:
        logger.warning("[Scheduler] apscheduler not installed — run: pip install apscheduler")

    logger.info("System Ready.")
    yield

    if scheduler and scheduler.running:
        scheduler.shutdown()
        logger.info("[Scheduler] Background jobs stopped.")


app = FastAPI(
    title="OmniCart API",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
    lifespan=lifespan,
    redirect_slashes=False,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

@app.exception_handler(Exception)
async def debug_exception_handler(request: Request, exc: Exception):
    error_msg = "".join(traceback.format_exception(None, exc, exc.__traceback__))
    logger.error(f"Global Crash: {error_msg}")
    return JSONResponse(status_code=500, content={"detail": "Internal Server Error", "traceback": error_msg})

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=settings.cors_allow_origin_regex,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
    max_age=3600,
)

app.include_router(auth.router,               prefix="/api")
app.include_router(users.router,              prefix="/api")
app.include_router(categories.router,         prefix="/api")
app.include_router(stores.router,             prefix="/api")
app.include_router(products.router,           prefix="/api")
app.include_router(orders.router,             prefix="/api")
app.include_router(orders.store_router,       prefix="/api")
app.include_router(cart.router,               prefix="/api")
app.include_router(delivery.router,           prefix="/api")
app.include_router(uploads.router,            prefix="/api")
app.include_router(dashboard.router,          prefix="/api")
app.include_router(wallet_router,             prefix="/api")
app.include_router(admin.router,              prefix="/api")
app.include_router(reviews.router,            prefix="/api")
app.include_router(supplier.router,           prefix="/api")
app.include_router(returns.router,            prefix="/api")
app.include_router(messages.router,           prefix="/api")
app.include_router(payments.router,           prefix="/api")
app.include_router(moncash_callback_router,   prefix="/api")
app.include_router(transporteurs.router,      prefix="/api")
app.include_router(webhooks.router,           prefix="/api")
app.include_router(debug_routes.router,       prefix="/api")
app.include_router(shipping_label.router,     prefix="/api")
app.include_router(payables.router,           prefix="/api")
app.include_router(kyc.router,               prefix="/api")
app.include_router(contract.router,          prefix="/api")
app.include_router(subscription.router,      prefix="/api")
app.include_router(resale.router,            prefix="/api")

STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(os.path.join(STATIC_DIR, "uploads"), exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
async def root():
    return {"message": "OmniCart API Running"}
