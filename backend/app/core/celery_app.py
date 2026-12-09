"""Celery application & periodic Beat schedule for automated market scans."""

from celery import Celery
from celery.schedules import crontab

from app.config import get_settings

settings = get_settings()

celery_app = Celery(
    "crypto_quant_screener",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.pipeline.scanner"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    worker_prefetch_multiplier=1,
    task_acks_late=True,
    beat_schedule={
        # Run 4H multi-exchange breakout scan 5 minutes after every 4H candle close
        "scan-4h-candle-close": {
            "task": "app.pipeline.scanner.run_scheduled_market_scan",
            "schedule": crontab(minute="5", hour="0,4,8,12,16,20"),
            "args": ("4h",),
        },
        # Run full daily deep scan & model refresh 10 minutes after 00:00 UTC close
        "scan-1d-deep-refresh": {
            "task": "app.pipeline.scanner.run_scheduled_market_scan",
            "schedule": crontab(minute="10", hour="0"),
            "args": ("1d",),
        },
    },
)
