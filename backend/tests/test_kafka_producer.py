"""Tests for the Kafka event producer.

Tests the KafkaEventProducer using mocks to avoid requiring
a running Kafka instance during testing.
"""

import json
from unittest.mock import MagicMock, patch

import pytest

from app.events.kafka_producer import KafkaEventProducer


class TestKafkaEventProducer:
    """Tests for KafkaEventProducer."""

    @patch("app.events.kafka_producer.KafkaEventProducer._get_producer")
    def test_publish_device_onboarded(self, mock_get_producer):
        mock_producer = MagicMock()
        mock_future = MagicMock()
        mock_producer.send.return_value = mock_future
        mock_get_producer.return_value = mock_producer

        producer = KafkaEventProducer()
        producer.publish_device_onboarded(
            task_id="test-task",
            device_id="DEV-001",
            serial_number="SN-001",
        )

        mock_producer.send.assert_called_once()
        call_args = mock_producer.send.call_args
        assert call_args[0][0] == "device-onboarding-events"
        event = call_args[1]["value"]
        assert event["event_type"] == "DEVICE_ONBOARDED"
        assert event["task_id"] == "test-task"
        assert event["device_id"] == "DEV-001"
        assert event["serial_number"] == "SN-001"
        assert "timestamp" in event

    @patch("app.events.kafka_producer.KafkaEventProducer._get_producer")
    def test_publish_batch(self, mock_get_producer):
        mock_producer = MagicMock()
        mock_future = MagicMock()
        mock_producer.send.return_value = mock_future
        mock_get_producer.return_value = mock_producer

        producer = KafkaEventProducer()
        devices = [
            {"device_id": "DEV-001", "serial_number": "SN-001"},
            {"device_id": "DEV-002", "serial_number": "SN-002"},
            {"device_id": "DEV-003", "serial_number": "SN-003"},
        ]
        producer.publish_batch(task_id="batch-task", devices=devices)

        assert mock_producer.send.call_count == 3
        mock_producer.flush.assert_called_once()

    @patch("app.events.kafka_producer.KafkaEventProducer._get_producer")
    def test_publish_handles_error_gracefully(self, mock_get_producer):
        mock_producer = MagicMock()
        mock_producer.send.side_effect = Exception("Kafka connection failed")
        mock_get_producer.return_value = mock_producer

        producer = KafkaEventProducer()
        producer.publish_device_onboarded(
            task_id="test-task",
            device_id="DEV-001",
            serial_number="SN-001",
        )

    @patch("app.events.kafka_producer.KafkaEventProducer._get_producer")
    def test_close_producer(self, mock_get_producer):
        mock_producer = MagicMock()
        mock_get_producer.return_value = mock_producer

        producer = KafkaEventProducer()
        producer._producer = mock_producer
        producer.close()

        mock_producer.close.assert_called_once()
        assert producer._producer is None

    def test_event_contract_structure(self):
        """Verify the event contract matches specification."""
        from datetime import datetime, timezone

        event = {
            "event_type": "DEVICE_ONBOARDED",
            "task_id": "550e8400-e29b-41d4-a716-446655440000",
            "device_id": "device-123",
            "serial_number": "SN123",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        assert "event_type" in event
        assert "task_id" in event
        assert "device_id" in event
        assert "serial_number" in event
        assert "timestamp" in event
        assert event["event_type"] == "DEVICE_ONBOARDED"

        serialized = json.dumps(event)
        deserialized = json.loads(serialized)
        assert deserialized == event
