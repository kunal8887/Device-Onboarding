"""Tests for the CSV row-level validation service.

Tests the CSVValidatorService for row validation, data cleaning,
and date parsing.
"""

import pytest

from app.services.csv_validator import CSVValidatorService


@pytest.fixture
def validator():
    return CSVValidatorService()


class TestRowValidation:
    """Tests for validate_row method."""

    def test_valid_row_all_fields(self, validator):
        row = {
            "device_id": "DEV-001",
            "serial_number": "SN-001",
            "mac_address": "AA:BB:CC:DD:EE:FF",
            "device_type": "router",
            "manufacturer": "Cisco",
            "firmware_version": "15.7",
            "ip_address": "192.168.1.1",
            "location": "Building A",
            "purchase_date": "2024-01-15",
        }
        errors = validator.validate_row(row, 1)
        assert errors == []

    def test_valid_row_required_only(self, validator):
        row = {
            "device_id": "DEV-001",
            "serial_number": "SN-001",
            "mac_address": "AA:BB:CC:DD:EE:FF",
            "device_type": "router",
        }
        errors = validator.validate_row(row, 1)
        assert errors == []

    def test_missing_device_id(self, validator):
        row = {
            "device_id": "",
            "serial_number": "SN-001",
            "mac_address": "AA:BB:CC:DD:EE:FF",
            "device_type": "router",
        }
        errors = validator.validate_row(row, 1)
        assert len(errors) == 1
        assert "device_id" in errors[0]

    def test_missing_multiple_required(self, validator):
        row = {
            "device_id": "",
            "serial_number": "",
            "mac_address": "AA:BB:CC:DD:EE:FF",
            "device_type": "router",
        }
        errors = validator.validate_row(row, 1)
        assert len(errors) == 2

    def test_invalid_mac_address(self, validator):
        row = {
            "device_id": "DEV-001",
            "serial_number": "SN-001",
            "mac_address": "INVALID",
            "device_type": "router",
        }
        errors = validator.validate_row(row, 1)
        assert len(errors) == 1
        assert "MAC" in errors[0]

    def test_invalid_ip_address(self, validator):
        row = {
            "device_id": "DEV-001",
            "serial_number": "SN-001",
            "mac_address": "AA:BB:CC:DD:EE:FF",
            "device_type": "router",
            "ip_address": "999.999.999.999",
        }
        errors = validator.validate_row(row, 1)
        assert len(errors) == 1
        assert "IPv4" in errors[0]

    def test_invalid_purchase_date(self, validator):
        row = {
            "device_id": "DEV-001",
            "serial_number": "SN-001",
            "mac_address": "AA:BB:CC:DD:EE:FF",
            "device_type": "router",
            "purchase_date": "not-a-date",
        }
        errors = validator.validate_row(row, 1)
        assert len(errors) == 1
        assert "purchase_date" in errors[0]

    def test_multiple_errors_same_row(self, validator):
        row = {
            "device_id": "",
            "serial_number": "SN-001",
            "mac_address": "INVALID",
            "device_type": "router",
            "ip_address": "bad-ip",
        }
        errors = validator.validate_row(row, 1)
        assert len(errors) == 3

    def test_optional_fields_empty(self, validator):
        row = {
            "device_id": "DEV-001",
            "serial_number": "SN-001",
            "mac_address": "AA:BB:CC:DD:EE:FF",
            "device_type": "router",
            "manufacturer": "",
            "firmware_version": "",
            "ip_address": "",
            "location": "",
            "purchase_date": "",
        }
        errors = validator.validate_row(row, 1)
        assert errors == []


class TestRowCleaning:
    """Tests for clean_row method."""

    def test_strips_whitespace(self, validator):
        row = {
            "device_id": "  DEV-001  ",
            "serial_number": " SN-001 ",
            "mac_address": "AA:BB:CC:DD:EE:FF",
            "device_type": "router",
        }
        cleaned = validator.clean_row(row)
        assert cleaned["device_id"] == "DEV-001"
        assert cleaned["serial_number"] == "SN-001"

    def test_converts_empty_to_none(self, validator):
        row = {
            "device_id": "DEV-001",
            "serial_number": "SN-001",
            "mac_address": "AA:BB:CC:DD:EE:FF",
            "device_type": "router",
            "manufacturer": "",
        }
        cleaned = validator.clean_row(row)
        assert cleaned["manufacturer"] is None

    def test_parses_valid_date(self, validator):
        row = {
            "device_id": "DEV-001",
            "serial_number": "SN-001",
            "mac_address": "AA:BB:CC:DD:EE:FF",
            "device_type": "router",
            "purchase_date": "2024-01-15",
        }
        cleaned = validator.clean_row(row)
        assert cleaned["purchase_date"] is not None

    def test_invalid_date_becomes_none(self, validator):
        row = {
            "device_id": "DEV-001",
            "serial_number": "SN-001",
            "mac_address": "AA:BB:CC:DD:EE:FF",
            "device_type": "router",
            "purchase_date": "invalid",
        }
        cleaned = validator.clean_row(row)
        assert cleaned["purchase_date"] is None

    def test_handles_nan_values(self, validator):
        row = {
            "device_id": "DEV-001",
            "serial_number": "SN-001",
            "mac_address": "AA:BB:CC:DD:EE:FF",
            "device_type": "router",
            "manufacturer": float("nan"),
        }
        cleaned = validator.clean_row(row)
        assert cleaned["manufacturer"] is None


class TestDateParsing:
    """Tests for date parsing."""

    def test_valid_iso_date(self, validator):
        result = validator._parse_date("2024-01-15")
        assert result is not None
        assert result.year == 2024
        assert result.month == 1
        assert result.day == 15

    def test_invalid_date_format(self, validator):
        assert validator._parse_date("15/01/2024") is None

    def test_invalid_date_string(self, validator):
        assert validator._parse_date("not-a-date") is None

    def test_empty_date(self, validator):
        assert validator._parse_date("") is None
