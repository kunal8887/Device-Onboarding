"""Kafka producer abstraction for device onboarding events.

Publishes structured events to the 'device-onboarding-events' Kafka topic
after successful database commits. Includes retry logic and graceful
error handling to prevent event publishing failures from blocking processing.
"""

import json
from datetime import datetime, timezone

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class KafkaEventProducer:
    """Produces device onboarding events to Kafka.

    Lazily initializes the Kafka producer on first use to avoid
    connection errors during module import.
    """

    def __init__(self) -> None:
        self._producer = None

    def _get_producer(self):
        """Lazily initialize the Kafka producer with retry configuration.

        Returns:
            A KafkaProducer instance.
        """
        if self._producer is None:
            try:
                from kafka import KafkaProducer

                self._producer = KafkaProducer(
                    bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS.split(","),
                    value_serializer=lambda v: json.dumps(v).encode("utf-8"),
                    retries=settings.KAFKA_RETRIES,
                    acks="all",
                    max_block_ms=5000,
                )
                logger.info(
                    f"Kafka producer connected to {settings.KAFKA_BOOTSTRAP_SERVERS}"
                )
            except Exception as e:
                logger.error(f"Failed to create Kafka producer: {e}")
                raise
        return self._producer

    def publish_device_onboarded(
        self, task_id: str, device_id: str, serial_number: str
    ) -> None:
        """Publish a DEVICE_ONBOARDED event to Kafka.

        Should only be called after the device has been successfully
        committed to the database.

        Args:
            task_id: The import task UUID.
            device_id: The onboarded device's unique identifier.
            serial_number: The onboarded device's serial number.
        """
        event = {
            "event_type": "DEVICE_ONBOARDED",
            "task_id": task_id,
            "device_id": device_id,
            "serial_number": serial_number,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        try:
            producer = self._get_producer()
            future = producer.send(settings.KAFKA_TOPIC, value=event)
            future.get(timeout=10)
            logger.info(
                f"Published DEVICE_ONBOARDED event: device_id={device_id}, task_id={task_id}"
            )
        except Exception as e:
            logger.error(
                f"Failed to publish Kafka event for device_id={device_id}: {e}"
            )

    def publish_batch(
        self, task_id: str, devices: list[dict]
    ) -> None:
        """Publish DEVICE_ONBOARDED events for a batch of devices.

        Args:
            task_id: The import task UUID.
            devices: List of dicts with 'device_id' and 'serial_number' keys.
        """
        for device in devices:
            self.publish_device_onboarded(
                task_id=task_id,
                device_id=device["device_id"],
                serial_number=device["serial_number"],
            )

        try:
            producer = self._get_producer()
            producer.flush(timeout=30)
        except Exception as e:
            logger.error(f"Failed to flush Kafka producer: {e}")

    def close(self) -> None:
        """Close the Kafka producer connection."""
        if self._producer:
            try:
                self._producer.close(timeout=5)
                logger.info("Kafka producer closed")
            except Exception as e:
                logger.error(f"Error closing Kafka producer: {e}")
            finally:
                self._producer = None
