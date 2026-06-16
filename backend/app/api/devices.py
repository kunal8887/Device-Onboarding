"""API endpoints for managing onboarded devices.

Exposes endpoints to query and list onboarded network devices.
"""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.device import Device
from app.schemas.device import DeviceResponse

router = APIRouter(prefix="/api/devices", tags=["Devices"])


@router.get(
    "",
    response_model=list[DeviceResponse],
    summary="List all onboarded devices",
    description=(
        "Retrieves a paginated list of all successfully onboarded network devices, "
        "ordered by creation date descending."
    ),
)
def list_devices(
    skip: int = 0,
    limit: int = 100,
    search: str = None,
    device_type: str = None,
    manufacturer: str = None,
    db: Session = Depends(get_db),
):
    """List onboarded devices with pagination, search, and filters."""
    stmt = select(Device)
    
    if search:
        search_term = f"%{search}%"
        stmt = stmt.filter(
            (Device.device_id.ilike(search_term)) |
            (Device.serial_number.ilike(search_term)) |
            (Device.mac_address.ilike(search_term)) |
            (Device.ip_address.ilike(search_term))
        )
    
    if device_type:
        stmt = stmt.filter(Device.device_type == device_type)
        
    if manufacturer:
        stmt = stmt.filter(Device.manufacturer == manufacturer)
        
    stmt = stmt.order_by(Device.created_at.desc()).offset(skip).limit(limit)
    devices = db.execute(stmt).scalars().all()
    return list(devices)
