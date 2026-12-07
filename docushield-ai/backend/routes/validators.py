"""Request-parameter validation helpers."""
from datetime import date

from errors import ValidationError


def parse_int(value, name, default=None, minimum=None, maximum=None):
    if value is None or value == "":
        if default is None:
            raise ValidationError(f"'{name}' is required.")
        return default
    if isinstance(value, (bool, float)):
        raise ValidationError(f"'{name}' must be an integer.")
    try:
        n = int(value)
    except (TypeError, ValueError):
        raise ValidationError(f"'{name}' must be an integer.")
    if minimum is not None and n < minimum:
        raise ValidationError(f"'{name}' must be >= {minimum}.")
    if maximum is not None and n > maximum:
        raise ValidationError(f"'{name}' must be <= {maximum}.")
    return n


def parse_choice(value, name, choices, default=None):
    if value is None or value == "":
        return default
    if value not in choices:
        raise ValidationError(f"'{name}' must be one of: {', '.join(choices)}.")
    return value


def parse_date(value, name):
    if not value:
        return None
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise ValidationError(f"'{name}' must be a date in YYYY-MM-DD format.")
