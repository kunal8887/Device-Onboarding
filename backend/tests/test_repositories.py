"""Tests for repository layer operations.

Tests DeviceRepository, ImportTaskRepository, and ImportErrorRepository
using an in-memory SQLite database.
"""

from datetime import datetime, timezone

import pytest

from app.models.device import Device
from app.models.import_error import ImportError as ImportErrorModel
from app.models.import_task import ImportTask
from app.repositories.device_repository import DeviceRepository
from app.repositories.import_error_repository import ImportErrorRepository
from app.repositories.import_task_repository import ImportTaskRepository
from app.schemas.device import DeviceCreate


class TestDeviceRepository:
    """Tests for DeviceRepository."""

    def test_create_device(self, db_session):
        repo = DeviceRepository(db_session)
        device_data = DeviceCreate(
            device_id="DEV-001",
            serial_number="SN-001",
            mac_address="AA:BB:CC:DD:EE:FF",
            device_type="router",
        )
        device = repo.create(device_data)
        db_session.commit()
        assert device.device_id == "DEV-001"
        assert device.serial_number == "SN-001"

    def test_get_by_device_id(self, db_session):
        repo = DeviceRepository(db_session)
        device_data = DeviceCreate(
            device_id="DEV-FIND",
            serial_number="SN-FIND",
            mac_address="AA:BB:CC:DD:EE:FF",
            device_type="router",
        )
        repo.create(device_data)
        db_session.commit()

        found = repo.get_by_device_id("DEV-FIND")
        assert found is not None
        assert found.device_id == "DEV-FIND"

    def test_get_by_device_id_not_found(self, db_session):
        repo = DeviceRepository(db_session)
        assert repo.get_by_device_id("NONEXISTENT") is None

    def test_get_by_serial_number(self, db_session):
        repo = DeviceRepository(db_session)
        device_data = DeviceCreate(
            device_id="DEV-SN",
            serial_number="SN-UNIQUE",
            mac_address="AA:BB:CC:DD:EE:FF",
            device_type="switch",
        )
        repo.create(device_data)
        db_session.commit()

        found = repo.get_by_serial_number("SN-UNIQUE")
        assert found is not None
        assert found.serial_number == "SN-UNIQUE"

    def test_batch_create(self, db_session):
        repo = DeviceRepository(db_session)
        devices = [
            DeviceCreate(
                device_id=f"DEV-BATCH-{i}",
                serial_number=f"SN-BATCH-{i}",
                mac_address="AA:BB:CC:DD:EE:FF",
                device_type="router",
            )
            for i in range(5)
        ]
        created = repo.batch_create(devices)
        db_session.commit()
        assert len(created) == 5

    def test_find_existing_device_ids(self, db_session):
        repo = DeviceRepository(db_session)
        for i in range(3):
            repo.create(DeviceCreate(
                device_id=f"EXIST-{i}",
                serial_number=f"SN-EXIST-{i}",
                mac_address="AA:BB:CC:DD:EE:FF",
                device_type="router",
            ))
        db_session.commit()

        existing = repo.find_existing_device_ids(["EXIST-0", "EXIST-1", "NONEXIST"])
        assert "EXIST-0" in existing
        assert "EXIST-1" in existing
        assert "NONEXIST" not in existing

    def test_find_existing_serial_numbers(self, db_session):
        repo = DeviceRepository(db_session)
        repo.create(DeviceCreate(
            device_id="DEV-SN-CHECK",
            serial_number="SN-CHECK-001",
            mac_address="AA:BB:CC:DD:EE:FF",
            device_type="router",
        ))
        db_session.commit()

        existing = repo.find_existing_serial_numbers(["SN-CHECK-001", "SN-NOPE"])
        assert "SN-CHECK-001" in existing
        assert "SN-NOPE" not in existing


class TestImportTaskRepository:
    """Tests for ImportTaskRepository."""

    def test_create_task(self, db_session):
        repo = ImportTaskRepository(db_session)
        task = repo.create(task_id="test-uuid-123", file_name="test.csv", total_records=100)
        assert task.task_id == "test-uuid-123"
        assert task.status == "PENDING"
        assert task.file_name == "test.csv"

    def test_get_by_task_id(self, db_session):
        repo = ImportTaskRepository(db_session)
        repo.create(task_id="find-me", file_name="find.csv")

        found = repo.get_by_task_id("find-me")
        assert found is not None
        assert found.task_id == "find-me"

    def test_get_by_task_id_not_found(self, db_session):
        repo = ImportTaskRepository(db_session)
        assert repo.get_by_task_id("nonexistent") is None

    def test_get_all(self, db_session):
        repo = ImportTaskRepository(db_session)
        for i in range(5):
            repo.create(task_id=f"task-{i}", file_name=f"file-{i}.csv")

        tasks = repo.get_all()
        assert len(tasks) == 5

    def test_get_all_pagination(self, db_session):
        repo = ImportTaskRepository(db_session)
        for i in range(10):
            repo.create(task_id=f"page-task-{i}", file_name=f"file-{i}.csv")

        page1 = repo.get_all(skip=0, limit=5)
        page2 = repo.get_all(skip=5, limit=5)
        assert len(page1) == 5
        assert len(page2) == 5

    def test_update_status_processing(self, db_session):
        repo = ImportTaskRepository(db_session)
        repo.create(task_id="status-test", file_name="test.csv")

        repo.update_status("status-test", "PROCESSING")
        task = repo.get_by_task_id("status-test")
        assert task.status == "PROCESSING"
        assert task.started_at is not None

    def test_update_status_completed(self, db_session):
        repo = ImportTaskRepository(db_session)
        repo.create(task_id="complete-test", file_name="test.csv")

        repo.update_status("complete-test", "COMPLETED")
        task = repo.get_by_task_id("complete-test")
        assert task.status == "COMPLETED"
        assert task.completed_at is not None

    def test_update_progress(self, db_session):
        repo = ImportTaskRepository(db_session)
        repo.create(task_id="progress-test", file_name="test.csv")

        repo.update_progress("progress-test", processed=50, successful=45, failed=5, total=100)
        task = repo.get_by_task_id("progress-test")
        assert task.processed_records == 50
        assert task.successful_records == 45
        assert task.failed_records == 5
        assert task.total_records == 100

    def test_set_error_summary(self, db_session):
        repo = ImportTaskRepository(db_session)
        repo.create(task_id="error-summary", file_name="test.csv")

        repo.set_error_summary("error-summary", "5 of 100 records failed")
        task = repo.get_by_task_id("error-summary")
        assert task.error_summary == "5 of 100 records failed"


class TestImportErrorRepository:
    """Tests for ImportErrorRepository."""

    def test_create_error(self, db_session):
        task_repo = ImportTaskRepository(db_session)
        task = task_repo.create(task_id="err-task", file_name="test.csv")

        error_repo = ImportErrorRepository(db_session)
        error = error_repo.create(
            import_task_id=task.id,
            row_number=5,
            device_id="DEV-ERR",
            error_message="Invalid MAC address",
        )
        db_session.commit()

        assert error.row_number == 5
        assert error.device_id == "DEV-ERR"

    def test_batch_create_errors(self, db_session):
        task_repo = ImportTaskRepository(db_session)
        task = task_repo.create(task_id="batch-err", file_name="test.csv")

        error_repo = ImportErrorRepository(db_session)
        errors = [
            {
                "import_task_id": task.id,
                "row_number": i,
                "device_id": f"DEV-{i}",
                "error_message": f"Error on row {i}",
            }
            for i in range(5)
        ]
        error_repo.batch_create(errors)
        db_session.commit()

        retrieved = error_repo.get_by_task_id(task.id)
        assert len(retrieved) == 5

    def test_get_by_task_id_pagination(self, db_session):
        task_repo = ImportTaskRepository(db_session)
        task = task_repo.create(task_id="page-err", file_name="test.csv")

        error_repo = ImportErrorRepository(db_session)
        for i in range(10):
            error_repo.create(
                import_task_id=task.id,
                row_number=i + 1,
                device_id=f"DEV-{i}",
                error_message=f"Error {i}",
            )
        db_session.commit()

        page1 = error_repo.get_by_task_id(task.id, skip=0, limit=5)
        assert len(page1) == 5

    def test_count_by_task_id(self, db_session):
        task_repo = ImportTaskRepository(db_session)
        task = task_repo.create(task_id="count-err", file_name="test.csv")

        error_repo = ImportErrorRepository(db_session)
        for i in range(7):
            error_repo.create(
                import_task_id=task.id,
                row_number=i + 1,
                device_id=f"DEV-{i}",
                error_message=f"Error {i}",
            )
        db_session.commit()

        count = error_repo.count_by_task_id(task.id)
        assert count == 7
