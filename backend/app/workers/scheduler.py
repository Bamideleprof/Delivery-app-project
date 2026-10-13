"""
In-process job scheduler.

Runs periodic background tasks alongside FastAPI. Uses APScheduler with
an AsyncIOScheduler so jobs can await database operations.

Jobs registered here:
    - order_expiry: every 60s, expire stale REQUESTED orders
    - auto_complete: every 5 min, auto-complete stale IN_TRANSIT orders

The scheduler is started on app startup and shut down on shutdown via
the FastAPI lifespan context.
"""

import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.workers.auto_complete import run_auto_complete
from app.workers.order_expiry import run_order_expiry

logger = logging.getLogger(__name__)

_scheduler: AsyncIOScheduler | None = None


def start_scheduler() -> None:
    """
    Create and start the scheduler. Idempotent — calling twice is safe.
    """
    global _scheduler
    if _scheduler is not None and _scheduler.running:
        logger.info("Scheduler already running.")
        return

    _scheduler = AsyncIOScheduler(timezone="UTC")

    # Expire stale REQUESTED orders every 60 seconds.
    _scheduler.add_job(
        run_order_expiry,
        trigger=IntervalTrigger(seconds=60),
        id="order_expiry",
        name="Expire stale requested orders",
        replace_existing=True,
        coalesce=True,
        max_instances=1,
    )

    # Auto-complete stale IN_TRANSIT orders every 5 minutes.
    _scheduler.add_job(
        run_auto_complete,
        trigger=IntervalTrigger(minutes=5),
        id="auto_complete",
        name="Auto-complete delivered-in-limbo orders",
        replace_existing=True,
        coalesce=True,
        max_instances=1,
    )

    _scheduler.start()
    logger.info(
        "Scheduler started with %d jobs.", len(_scheduler.get_jobs())
    )


def shutdown_scheduler() -> None:
    """Stop the scheduler cleanly if running."""
    global _scheduler
    if _scheduler is not None and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped.")
        _scheduler = None