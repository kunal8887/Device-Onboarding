"""CSV row-level validation service.

Validates individual CSV rows against the defined schema rules including
required field presence, MAC address format, IPv4 format, and data types.
"""

from datetime import date, datetime

from app.core.logging import get_logger
from app.utils.validators import validate_ipv4, validate_mac_address, validate_required_field

logger = get_logger(__name__)


class CSVValidatorService:
    """Validates individual rows from the device CSV against business rules."""

    REQUIRED_FIELDS = ["device_id", "serial_number", "mac_address", "device_type"]

    def validate_row(self, row: dict, row_number: int) -> list[str]:
        """Validate a single CSV row against all validation rules.

        Checks required fields, MAC address format, IPv4 format,
        and purchase_date format. Returns all errors found (not just the first).

        Args:
            row: Dictionary of column_name -> value for one CSV row.
            row_number: The 1-based row number for error reporting.

        Returns:
            List of error message strings. Empty list means the row is valid.
        """
        errors: list[str] = []

        for field in self.REQUIRED_FIELDS:
            value = row.get(field)
            error = validate_required_field(value, field)
            if error:
                errors.append(error)

        mac = row.get("mac_address")
        if mac and str(mac).strip():
            if not validate_mac_address(str(mac).strip()):
                errors.append(
                    f"Invalid MAC address format: '{mac}'. Expected XX:XX:XX:XX:XX:XX"
                )

        ip = row.get("ip_address")
        if ip and str(ip).strip():
            if not validate_ipv4(str(ip).strip()):
                errors.append(f"Invalid IPv4 address: '{ip}'")

        purchase_date = row.get("purchase_date")
        if purchase_date and str(purchase_date).strip():
            parsed = self._parse_date(str(purchase_date).strip())
            if parsed is None:
                errors.append(
                    f"Invalid purchase_date format: '{purchase_date}'. Expected YYYY-MM-DD"
                )

        return errors

    def clean_row(self, row: dict) -> dict:
        """Clean and normalize a CSV row's values.

        Strips whitespace from strings, converts empty strings to None,
        and parses the purchase_date field.

        Args:
            row: Raw dictionary from CSV parsing.

        Returns:
            Cleaned dictionary ready for ORM insertion.
        """
        cleaned: dict = {}
        for key, value in row.items():
            if value is None or (isinstance(value, float) and str(value) == "nan"):
                cleaned[key] = None
            elif isinstance(value, str):
                stripped = value.strip()
                cleaned[key] = stripped if stripped else None
            else:
                cleaned[key] = value

        if cleaned.get("purchase_date"):
            parsed = self._parse_date(str(cleaned["purchase_date"]))
            cleaned["purchase_date"] = parsed
        else:
            cleaned["purchase_date"] = None

        return cleaned

    @staticmethod
    def _parse_date(date_str: str) -> date | None:
        """Parse a date string in YYYY-MM-DD format.

        Args:
            date_str: The date string to parse.

        Returns:
            A date object if parsing succeeds, None otherwise.
        """
        try:
            return datetime.strptime(date_str, "%Y-%m-%d").date()
        except (ValueError, TypeError):
            return None
