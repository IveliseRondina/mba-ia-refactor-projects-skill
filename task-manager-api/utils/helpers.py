from datetime import datetime, timezone
import re

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$")


def utc_now() -> datetime:
    """Return naive UTC datetime without using deprecated datetime.utcnow()."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def calculate_percentage(part: int, total: int) -> float:
    if total == 0:
        return 0
    return round((part / total) * 100, 2)


def validate_email(email: str) -> bool:
    return bool(email and EMAIL_REGEX.match(email))


def parse_date(date_string: str) -> datetime | None:
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(date_string, fmt)
        except ValueError:
            continue
    return None
