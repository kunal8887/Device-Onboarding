"""Device service for higher-level device operations.

Provides business-logic methods that sit above the repository layer
for device-related operations used by the API endpoints.
"""

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.device import Device
from app.repositories.device_repository import DeviceRepository

logger = get_logger(__name__)


class DeviceService:
    """Business logic for device operations."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.device_repo = DeviceRepository(db)

    def get_device_by_id(self, device_id: str) -> Device | None:
        """Find a device by its device_id.

        Args:
            device_id: The unique device identifier.

        Returns:
            The matching Device or None.
        """
        return self.device_repo.get_by_device_id(device_id)

    def get_total_count(self) -> int:
        """Get the total number of onboarded devices.

        Returns:
            Integer count of all device records.
        """
        return self.device_repo.count_all()
