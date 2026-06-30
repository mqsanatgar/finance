# backend/core/validators.py
import re

from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

# ============ PHONE VALIDATORS ============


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


# ============ EMAIL VALIDATORS ============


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


# ============ USERNAME VALIDATORS ============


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


# ============ CARD VALIDATORS ============


def validate_card_number(value):
    """Validate card number format."""
    if not value:
        raise ValidationError(_("Card number is required"), code="required")

    # Remove spaces and dashes
    cleaned = re.sub(r"[\s\-]", "", str(value))

    if not re.match(r"^\d{16}$", cleaned):
        raise ValidationError(
            _("Card number must be exactly 16 digits."), code="invalid_card"
        )

    # Luhn algorithm check (basic credit card validation)
    if not luhn_check(cleaned):
        raise ValidationError(_("Invalid card number."), code="invalid_card")

    return cleaned


def validate_expiry_date(value):
    """Validate that expiry date is in the future."""
    if not value:
        raise ValidationError(_("Expiry date is required"), code="required")

    from datetime import date

    if value < date.today():
        raise ValidationError(_("Expiry date must be in the future."), code="expired")

    return value


def validate_cvv(value):
    """Validate CVV code."""
    if not value:
        raise ValidationError(_("CVV is required"), code="required")

    if not re.match(r"^\d{3,4}$", str(value)):
        raise ValidationError(_("CVV must be 3 or 4 digits."), code="invalid_cvv")

    return value


# ============ COLOR VALIDATORS ============


def validate_color_hex(value):
    """Validate hex color code."""
    if not value:
        return value

    # Check for hex color format: #RGB or #RRGGBB
    pattern = r"^#([A-Fa-f0-9]{6}|[A-Fa-f0-9]{3})$"
    if not re.match(pattern, value):
        raise ValidationError(
            _("Color must be a valid hex code (e.g., #FF5733 or #F53)"),
            code="invalid_color",
        )

    return value


def validate_color_name(value):
    """Validate CSS color name."""
    if not value:
        return value

    # List of common CSS color names
    css_colors = [
        "aliceblue",
        "antiquewhite",
        "aqua",
        "aquamarine",
        "azure",
        "beige",
        "bisque",
        "black",
        "blanchedalmond",
        "blue",
        "blueviolet",
        "brown",
        "burlywood",
        "cadetblue",
        "chartreuse",
        "chocolate",
        "coral",
        "cornflowerblue",
        "cornsilk",
        "crimson",
        "cyan",
        "darkblue",
        "darkcyan",
        "darkgoldenrod",
        "darkgray",
        "darkgreen",
        "darkgrey",
        "darkkhaki",
        "darkmagenta",
        "darkolivegreen",
        "darkorange",
        "darkorchid",
        "darkred",
        "darksalmon",
        "darkseagreen",
        "darkslateblue",
        "darkslategray",
        "darkturquoise",
        "darkviolet",
        "deeppink",
        "deepskyblue",
        "dimgray",
        "dodgerblue",
        "firebrick",
        "floralwhite",
        "forestgreen",
        "fuchsia",
        "gainsboro",
        "ghostwhite",
        "gold",
        "goldenrod",
        "gray",
        "green",
        "greenyellow",
        "honeydew",
        "hotpink",
        "indianred",
        "indigo",
        "ivory",
        "khaki",
        "lavender",
        "lavenderblush",
        "lawngreen",
        "lemonchiffon",
        "lightblue",
        "lightcoral",
        "lightcyan",
        "lightgoldenrodyellow",
        "lightgray",
        "lightgreen",
        "lightgrey",
        "lightpink",
        "lightsalmon",
        "lightseagreen",
        "lightskyblue",
        "lightslategray",
        "lightsteelblue",
        "lightyellow",
        "lime",
        "limegreen",
        "linen",
        "magenta",
        "maroon",
        "mediumaquamarine",
        "mediumblue",
        "mediumorchid",
        "mediumpurple",
        "mediumseagreen",
        "mediumslateblue",
        "mediumspringgreen",
        "mediumturquoise",
        "mediumvioletred",
        "midnightblue",
        "mintcream",
        "mistyrose",
        "moccasin",
        "navajowhite",
        "navy",
        "oldlace",
        "olive",
        "olivedrab",
        "orange",
        "orangered",
        "orchid",
        "palegoldenrod",
        "palegreen",
        "paleturquoise",
        "palevioletred",
        "papayawhip",
        "peachpuff",
        "peru",
        "pink",
        "plum",
        "powderblue",
        "purple",
        "rebeccapurple",
        "red",
        "rosybrown",
        "royalblue",
        "saddlebrown",
        "salmon",
        "sandybrown",
        "seagreen",
        "seashell",
        "sienna",
        "silver",
        "skyblue",
        "slateblue",
        "slategray",
        "snow",
        "springgreen",
        "steelblue",
        "tan",
        "teal",
        "thistle",
        "tomato",
        "turquoise",
        "violet",
        "wheat",
        "white",
        "whitesmoke",
        "yellow",
        "yellowgreen",
    ]

    if value.lower() not in css_colors:
        raise ValidationError(_("Invalid CSS color name"), code="invalid_color_name")

    return value


# ============ HELPER FUNCTIONS ============


def luhn_check(card_number):
    """Implement Luhn algorithm for credit card validation."""
    total = 0
    reverse_digits = card_number[::-1]

    for i, digit in enumerate(reverse_digits):
        n = int(digit)
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n

    return total % 10 == 0


# ============ CATEGORY VALIDATORS ============


def validate_category_name(value):
    """Validate category name."""
    if not value or len(value.strip()) < 2:
        raise ValidationError(
            _("Category name must be at least 2 characters long"), code="name_too_short"
        )

    if len(value) > 100:
        raise ValidationError(
            _("Category name must be less than 100 characters"), code="name_too_long"
        )

    return value.strip()


# ============ AMOUNT VALIDATORS ============


def validate_positive_amount(value):
    """Validate that amount is positive."""
    if value is None:
        return value

    from decimal import Decimal

    if Decimal(str(value)) <= 0:
        raise ValidationError(
            _("Amount must be greater than zero"), code="invalid_amount"
        )

    return value


def validate_non_negative_amount(value):
    """Validate that amount is non-negative."""
    if value is None:
        return value

    from decimal import Decimal

    if Decimal(str(value)) < 0:
        raise ValidationError(_("Amount cannot be negative"), code="invalid_amount")

    return value


# ============ DATE VALIDATORS ============


def validate_future_date(value):
    """Validate that date is in the future."""
    if not value:
        return value

    from django.utils import timezone

    if value <= timezone.now().date():
        raise ValidationError(_("Date must be in the future"), code="past_date")

    return value


def validate_past_date(value):
    """Validate that date is in the past."""
    if not value:
        return value

    from django.utils import timezone

    if value >= timezone.now().date():
        raise ValidationError(_("Date must be in the past"), code="future_date")

    return value
