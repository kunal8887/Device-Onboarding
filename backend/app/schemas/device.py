"""Pydantic schemas for Device create and response operations.

Defines the data contracts for device records coming from CSV rows
and for API responses returning device information.
"""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


class DeviceCreate(BaseModel):
    """Schema for creating a new device record from CSV data."""

    device_id: str
    serial_number: str
    mac_address: str
    device_type: str
    manufacturer: str | None = None
    firmware_version: str | None = None
    ip_address: str | None = None
    location: str | None = None
    purchase_date: date | None = None


class DeviceResponse(BaseModel):
    """Schema for returning device data in API responses."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    device_id: str
    serial_number: str
    mac_address: str
    device_type: str
    manufacturer: str | None = None
    firmware_version: str | None = None
    ip_address: str | None = None
    location: str | None = None
    purchase_date: date | None = None
    created_at: datetime
    updated_at: datetime
