"""Repository for Device CRUD operations.

Encapsulates all database access for the Device model, providing
methods for creation, querying, batch insertion, and duplicate detection.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.device import Device
from app.schemas.device import DeviceCreate

logger = get_logger(__name__)


class DeviceRepository:
    """Data access layer for Device records."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, device_data: DeviceCreate) -> Device:
        """Create a single device record.

        Args:
            device_data: Validated device data from CSV row.

        Returns:
            The created Device ORM instance.
        """
        device = Device(**device_data.model_dump())
        self.db.add(device)
        self.db.flush()
        return device

    def batch_create(self, devices: list[DeviceCreate]) -> list[Device]:
        """Insert multiple device records in a single batch.

        Args:
            devices: List of validated device data.

        Returns:
            List of created Device ORM instances.
        """
        device_objects = [Device(**d.model_dump()) for d in devices]
        self.db.add_all(device_objects)
        self.db.flush()
        return device_objects

    def get_by_device_id(self, device_id: str) -> Device | None:
        """Find a device by its unique device_id.

        Args:
            device_id: The device identifier to search for.

        Returns:
            The matching Device or None.
        """
        stmt = select(Device).where(Device.device_id == device_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def get_by_serial_number(self, serial_number: str) -> Device | None:
        """Find a device by its unique serial number.

        Args:
            serial_number: The serial number to search for.

        Returns:
            The matching Device or None.
        """
        stmt = select(Device).where(Device.serial_number == serial_number)
        return self.db.execute(stmt).scalar_one_or_none()

    def find_existing_device_ids(self, device_ids: list[str]) -> set[str]:
        """Check which device_ids already exist in the database.

        Args:
            device_ids: List of device IDs to check.

        Returns:
            Set of device_ids that already exist.
        """
        if not device_ids:
            return set()
        stmt = select(Device.device_id).where(Device.device_id.in_(device_ids))
        results = self.db.execute(stmt).scalars().all()
        return set(results)

    def find_existing_serial_numbers(self, serial_numbers: list[str]) -> set[str]:
        """Check which serial numbers already exist in the database.

        Args:
            serial_numbers: List of serial numbers to check.

        Returns:
            Set of serial numbers that already exist.
        """
        if not serial_numbers:
            return set()
        stmt = select(Device.serial_number).where(Device.serial_number.in_(serial_numbers))
        results = self.db.execute(stmt).scalars().all()
        return set(results)

    def count_all(self) -> int:
        """Return total count of devices in the database.

        Returns:
            Integer count of all device records.
        """
        stmt = select(Device)
        return len(self.db.execute(stmt).scalars().all())
