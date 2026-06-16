"""Shared test fixtures and configuration for the pytest suite.

Provides database session fixtures using an in-memory SQLite database,
a FastAPI test client, and sample data factories.
"""

import os
import tempfile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["REDIS_URL"] = "redis://localhost:6379/0"
os.environ["CELERY_BROKER_URL"] = "redis://localhost:6379/0"
os.environ["CELERY_RESULT_BACKEND"] = "redis://localhost:6379/1"
os.environ["KAFKA_BOOTSTRAP_SERVERS"] = "localhost:9092"
os.environ["UPLOAD_DIR"] = tempfile.mkdtemp()

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models import Device, ImportError, ImportTask


@pytest.fixture(scope="function")
def db_engine():
    """Create an in-memory SQLite engine for testing."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def db_session(db_engine):
    """Create a database session for testing."""
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=db_engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(scope="function")
def client(db_session):
    """Create a FastAPI test client with database dependency override."""

    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def sample_csv_content():
    """Return valid CSV content for testing."""
    return (
        "device_id,serial_number,mac_address,device_type,manufacturer,"
        "firmware_version,ip_address,location,purchase_date\n"
        "DEV-001,SN-001,AA:BB:CC:DD:EE:01,router,Cisco,15.7.3,"
        "192.168.1.1,Building A,2024-01-15\n"
        "DEV-002,SN-002,AA:BB:CC:DD:EE:02,switch,Juniper,21.4R3,"
        "10.0.0.1,Building B,2024-02-20\n"
        "DEV-003,SN-003,AA:BB:CC:DD:EE:03,access_point,Aruba,8.10.0,"
        "172.16.0.1,Building C,2024-03-10\n"
    )


@pytest.fixture
def sample_csv_with_errors():
    """Return CSV content with validation errors for testing."""
    return (
        "device_id,serial_number,mac_address,device_type,manufacturer,"
        "firmware_version,ip_address,location,purchase_date\n"
        "DEV-001,SN-001,AA:BB:CC:DD:EE:01,router,Cisco,15.7.3,"
        "192.168.1.1,Building A,2024-01-15\n"
        ",SN-002,AA:BB:CC:DD:EE:02,switch,Juniper,21.4R3,"
        "10.0.0.1,Building B,2024-02-20\n"
        "DEV-003,SN-003,INVALID_MAC,access_point,Aruba,8.10.0,"
        "172.16.0.1,Building C,2024-03-10\n"
        "DEV-004,SN-004,AA:BB:CC:DD:EE:04,firewall,Palo Alto,10.2.5,"
        "999.999.999.999,Building D,2024-04-05\n"
    )


@pytest.fixture
def sample_device_data():
    """Return a valid device data dictionary."""
    return {
        "device_id": "DEV-TEST-001",
        "serial_number": "SN-TEST-001",
        "mac_address": "AA:BB:CC:DD:EE:FF",
        "device_type": "router",
        "manufacturer": "Cisco",
        "firmware_version": "15.7.3",
        "ip_address": "192.168.1.1",
        "location": "Test Building",
        "purchase_date": "2024-01-15",
    }


@pytest.fixture
def tmp_csv_file(sample_csv_content):
    """Create a temporary CSV file with sample content."""
    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False)
    tmp.write(sample_csv_content)
    tmp.close()
    yield tmp.name
    os.unlink(tmp.name)
