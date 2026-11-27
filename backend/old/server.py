import sys
import os
import logging

# Add current directory to sys.path to support 'from database import ...' style
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from contextlib import asynccontextmanager
from config import settings
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import init_db, engine
from routers import auth, users, categories, stores, products, orders, delivery, admin, debug_routes, uploads, dashboard, reviews, supplier, cart, returns
from routers import shipping_label
from routers import payments
from routers import payables
from sqlmodel import select
from models import Category
from sqlalchemy.orm import sessionmaker
from sqlmodel.ext.asyncio.session import AsyncSession

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def init_default_categories():
    try:
        async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        async with async_session() as session:
            result = await session.exec(select(Category))
            if not result.first():
                logger.info("Creating default categories...")
                default_categories = [
                    {"name": "Électronique",   "slug": "electronique",   "description": "Smartphones, ordinateurs, accessoires tech"},
                    {"name": "Mode",           "slug": "mode",           "description": "Vêtements, chaussures, accessoires"},
                    {"name": "Maison",         "slug": "maison",         "description": "Décoration, meubles, électroménager"},
                    {"name": "Beauté & Santé", "slug": "beaute-sante",   "description": "Cosmétiques, soins, bien-être"},
                    {"name": "Sports & Loisirs","slug": "sports-loisirs","description": "Équipements sportifs, jeux, hobbies"},
                    {"name": "Alimentation",   "slug": "alimentation",   "description": "Produits alimentaires, boissons"},
                    {"name": "Services",       "slug": "services",       "description": "Services professionnels et artisanaux"},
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
    logger.info("Starting up Server...")
    await init_db()

    try:
        from migrations.migrate_order_items import run_migrations
        await run_migrations(engine)
    except Exception as mig_error:
        logger.error(f"[Migration] Erreur lors des migrations: {mig_error}", exc_info=True)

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

        async def _job_runner(job_fn):
            async_session = sm(_engine, class_=ASession, expire_on_commit=False)
            async with async_session() as session:
                await job_fn(session)

        scheduler = AsyncIOScheduler()
        scheduler.add_job(_job_runner, IntervalTrigger(hours=1), args=[run_fund_release_job],       id="fund_release",       replace_existing=True)
        scheduler.add_job(_job_runner, IntervalTrigger(hours=1), args=[run_delivery_alert_job],     id="delivery_alerts",    replace_existing=True)
        scheduler.add_job(_job_runner, IntervalTrigger(hours=1), args=[run_dispute_escalation_job], id="dispute_escalation", replace_existing=True)
        scheduler.start()
        logger.info("[Scheduler] Background jobs started (fund_release + delivery_alerts + dispute_escalation, hourly).")
    except ImportError:
        logger.warning("[Scheduler] apscheduler not installed — background jobs disabled. Run: pip install apscheduler")

    logger.info("System Ready.")
    yield

    if scheduler and scheduler.running:
        scheduler.shutdown()
        logger.info("[Scheduler] Background jobs stopped.")


app = FastAPI(title="BuyMoreEasy API", lifespan=lifespan)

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

app.include_router(auth.router,          prefix="/api")
app.include_router(users.router,         prefix="/api")
app.include_router(categories.router,    prefix="/api")
app.include_router(stores.router,        prefix="/api")
app.include_router(products.router,      prefix="/api")
app.include_router(orders.router,        prefix="/api")
app.include_router(orders.store_router,  prefix="/api")
app.include_router(delivery.router,      prefix="/api")
app.include_router(admin.router,         prefix="/api")
app.include_router(debug_routes.router,  prefix="/api")
app.include_router(uploads.router,       prefix="/api")
app.include_router(dashboard.router,     prefix="/api")
app.include_router(reviews.router,       prefix="/api")
app.include_router(supplier.router,      prefix="/api")
app.include_router(cart.router,          prefix="/api")
app.include_router(shipping_label.router,prefix="/api")
app.include_router(returns.router,       prefix="/api")
app.include_router(payments.router,      prefix="/api")
app.include_router(payables.router,      prefix="/api")


@app.get("/")
async def root():
    return {"message": "BuyMoreEasy Server Running (Merged Version)"}
