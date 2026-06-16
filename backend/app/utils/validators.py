"""Field-level validation utilities for device data.

Provides reusable validation functions for MAC addresses, IPv4 addresses,
and other field-specific rules used during CSV processing.
"""

import re
from ipaddress import AddressValueError, IPv4Address

MAC_ADDRESS_PATTERN = re.compile(r"^[0-9A-Fa-f]{2}(:[0-9A-Fa-f]{2}){5}$")

REQUIRED_COLUMNS = {"device_id", "serial_number", "mac_address", "device_type"}
OPTIONAL_COLUMNS = {"manufacturer", "firmware_version", "ip_address", "location", "purchase_date"}
ALL_COLUMNS = REQUIRED_COLUMNS | OPTIONAL_COLUMNS


def validate_mac_address(mac: str) -> bool:
    """Validate a MAC address against the XX:XX:XX:XX:XX:XX format.

    Args:
        mac: The MAC address string to validate.

    Returns:
        True if the MAC address is valid, False otherwise.

    Examples:
        >>> validate_mac_address("AA:BB:CC:DD:EE:FF")
        True
        >>> validate_mac_address("12:34:56:78:9A:BC")
        True
        >>> validate_mac_address("AABBCCDDEEFF")
        False
        >>> validate_mac_address("AA-BB-CC-DD-EE-FF")
        False
    """
    if not mac or not isinstance(mac, str):
        return False
    return bool(MAC_ADDRESS_PATTERN.match(mac.strip()))


def validate_ipv4(ip: str) -> bool:
    """Validate an IPv4 address.

    Args:
        ip: The IPv4 address string to validate.

    Returns:
        True if the IPv4 address is valid, False otherwise.

    Examples:
        >>> validate_ipv4("192.168.1.1")
        True
        >>> validate_ipv4("10.0.0.1")
        True
        >>> validate_ipv4("999.999.999.999")
        False
        >>> validate_ipv4("abc.def.ghi.jkl")
        False
    """
    if not ip or not isinstance(ip, str):
        return False
    try:
        IPv4Address(ip.strip())
        return True
    except (AddressValueError, ValueError):
        return False


def validate_required_field(value: str | None, field_name: str) -> str | None:
    """Validate that a required field is present and non-empty.

    Args:
        value: The field value to check.
        field_name: The name of the field (for error messages).

    Returns:
        Error message string if validation fails, None if valid.
    """
    if value is None or (isinstance(value, str) and value.strip() == ""):
        return f"Required field '{field_name}' is missing or empty"
    return None


def validate_csv_headers(headers: list[str]) -> list[str]:
    """Validate that the CSV file contains all required column headers.

    Args:
        headers: List of column header names from the CSV.

    Returns:
        List of error messages for missing required columns.
    """
    normalized_headers = {h.strip().lower() for h in headers}
    errors = []
    for col in REQUIRED_COLUMNS:
        if col not in normalized_headers:
            errors.append(f"Missing required column: '{col}'")
    return errors
