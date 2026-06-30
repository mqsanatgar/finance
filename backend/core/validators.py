# apps/core/validators.py
import re

from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _


def validate_card_number(value):
    """Validate card number format"""
    if not re.match(r"^\d{16}$", value):
        raise ValidationError(_("Card number must be exactly 16 digits."))


def validate_expiry_date(value):
    """Validate that expiry date is in the future"""
    from datetime import date

    if value < date.today():
        raise ValidationError(_("Expiry date must be in the future."))


def validate_cvv(value):
    """Validate CVV code"""
    if not re.match(r"^\d{3,4}$", value):
        raise ValidationError(_("CVV must be 3 or 4 digits."))


def validate_currency(value):
    """Validate currency code"""
    allowed_currencies = ["USD", "EUR", "GBP", "JPY", "CAD", "AUD"]
    if value not in allowed_currencies:
        raise ValidationError(
            _(f'Currency must be one of: {", ".join(allowed_currencies)}')
        )


def validate_phone_number(value):
    """
    Validate phone number format.
    Supports international format with country code.
    """
    if not value:
        return value

    # Remove any whitespace, dashes, parentheses, or dots
    cleaned = re.sub(r"[\s\-\(\)\.]", "", value)

    # Check if it starts with + and has digits
    if not re.match(r"^\+?\d{7,15}$", cleaned):
        raise ValidationError(
            _("Phone number must be in international format (e.g., +1234567890)"),
            code="invalid_phone",
        )

    # Check if it's a valid length
    if len(cleaned) < 7 or len(cleaned) > 15:
        raise ValidationError(
            _("Phone number must be between 7 and 15 digits"), code="invalid_length"
        )

    return value


def validate_phone_number_optional(value):
    """
    Validate phone number but allow empty/None values.
    """
    if not value:
        return value
    return validate_phone_number(value)


def validate_username(value):
    """
    Validate username format.
    """
    if not value:
        raise ValidationError(_("Username is required"), code="required")

    if not re.match(r"^[\w.@+-]+$", value):
        raise ValidationError(
            _("Username can only contain letters, digits, and @/./+/-/_ characters"),
            code="invalid_username",
        )

    return value


def validate_email(value):
    """
    Validate email format.
    """
    if not value:
        raise ValidationError(_("Email is required"), code="required")

    # Simple email validation
    if not re.match(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$", value):
        raise ValidationError(_("Enter a valid email address"), code="invalid_email")

    return value
