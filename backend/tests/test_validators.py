"""Tests for field-level validation utilities.

Tests MAC address validation, IPv4 validation, required field checks,
and CSV header validation.
"""

import pytest

from app.utils.validators import (
    validate_csv_headers,
    validate_ipv4,
    validate_mac_address,
    validate_required_field,
)


class TestMACAddressValidation:
    """Tests for MAC address format validation."""

    def test_valid_mac_uppercase(self):
        assert validate_mac_address("AA:BB:CC:DD:EE:FF") is True

    def test_valid_mac_lowercase(self):
        assert validate_mac_address("aa:bb:cc:dd:ee:ff") is True

    def test_valid_mac_mixed_case(self):
        assert validate_mac_address("Aa:Bb:Cc:Dd:Ee:Ff") is True

    def test_valid_mac_with_numbers(self):
        assert validate_mac_address("12:34:56:78:9A:BC") is True

    def test_valid_mac_all_zeros(self):
        assert validate_mac_address("00:00:00:00:00:00") is True

    def test_invalid_mac_dashes(self):
        assert validate_mac_address("AA-BB-CC-DD-EE-FF") is False

    def test_invalid_mac_no_separators(self):
        assert validate_mac_address("AABBCCDDEEFF") is False

    def test_invalid_mac_dots(self):
        assert validate_mac_address("AABB.CCDD.EEFF") is False

    def test_invalid_mac_too_short(self):
        assert validate_mac_address("AA:BB:CC:DD:EE") is False

    def test_invalid_mac_too_long(self):
        assert validate_mac_address("AA:BB:CC:DD:EE:FF:00") is False

    def test_invalid_mac_non_hex(self):
        assert validate_mac_address("GG:HH:II:JJ:KK:LL") is False

    def test_invalid_mac_empty(self):
        assert validate_mac_address("") is False

    def test_invalid_mac_none(self):
        assert validate_mac_address(None) is False

    def test_valid_mac_with_whitespace(self):
        assert validate_mac_address("  AA:BB:CC:DD:EE:FF  ") is True


class TestIPv4Validation:
    """Tests for IPv4 address validation."""

    def test_valid_ipv4_private_class_c(self):
        assert validate_ipv4("192.168.1.1") is True

    def test_valid_ipv4_private_class_a(self):
        assert validate_ipv4("10.0.0.1") is True

    def test_valid_ipv4_private_class_b(self):
        assert validate_ipv4("172.16.0.1") is True

    def test_valid_ipv4_loopback(self):
        assert validate_ipv4("127.0.0.1") is True

    def test_valid_ipv4_max(self):
        assert validate_ipv4("255.255.255.255") is True

    def test_valid_ipv4_min(self):
        assert validate_ipv4("0.0.0.0") is True

    def test_invalid_ipv4_out_of_range(self):
        assert validate_ipv4("999.999.999.999") is False

    def test_invalid_ipv4_letters(self):
        assert validate_ipv4("abc.def.ghi.jkl") is False

    def test_invalid_ipv4_too_few_octets(self):
        assert validate_ipv4("192.168.1") is False

    def test_invalid_ipv4_too_many_octets(self):
        assert validate_ipv4("192.168.1.1.1") is False

    def test_invalid_ipv4_empty(self):
        assert validate_ipv4("") is False

    def test_invalid_ipv4_none(self):
        assert validate_ipv4(None) is False

    def test_invalid_ipv4_ipv6(self):
        assert validate_ipv4("::1") is False

    def test_valid_ipv4_with_whitespace(self):
        assert validate_ipv4("  192.168.1.1  ") is True

    def test_invalid_ipv4_negative_octet(self):
        assert validate_ipv4("-1.0.0.0") is False


class TestRequiredFieldValidation:
    """Tests for required field validation."""

    def test_valid_field(self):
        assert validate_required_field("value", "test_field") is None

    def test_empty_string(self):
        result = validate_required_field("", "test_field")
        assert result is not None
        assert "test_field" in result

    def test_whitespace_only(self):
        result = validate_required_field("   ", "test_field")
        assert result is not None

    def test_none_value(self):
        result = validate_required_field(None, "test_field")
        assert result is not None


class TestCSVHeaderValidation:
    """Tests for CSV header validation."""

    def test_valid_headers_all_columns(self):
        headers = [
            "device_id", "serial_number", "mac_address", "device_type",
            "manufacturer", "firmware_version", "ip_address", "location", "purchase_date",
        ]
        assert validate_csv_headers(headers) == []

    def test_valid_headers_required_only(self):
        headers = ["device_id", "serial_number", "mac_address", "device_type"]
        assert validate_csv_headers(headers) == []

    def test_missing_device_id(self):
        headers = ["serial_number", "mac_address", "device_type"]
        errors = validate_csv_headers(headers)
        assert len(errors) == 1
        assert "device_id" in errors[0]

    def test_missing_multiple_required(self):
        headers = ["mac_address"]
        errors = validate_csv_headers(headers)
        assert len(errors) == 3

    def test_empty_headers(self):
        errors = validate_csv_headers([])
        assert len(errors) == 4

    def test_headers_with_whitespace(self):
        headers = ["  device_id  ", " serial_number", "mac_address ", "device_type"]
        assert validate_csv_headers(headers) == []

    def test_headers_case_insensitive(self):
        headers = ["DEVICE_ID", "Serial_Number", "MAC_ADDRESS", "Device_Type"]
        assert validate_csv_headers(headers) == []
