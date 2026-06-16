"""Celery application configuration.

Configures the Celery instance with Redis as both broker and result backend.
Task modules are auto-discovered from the app.workers package.
"""

from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "device_onboarding",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.workers.csv_processor"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_reject_on_worker_lost=True,
)
