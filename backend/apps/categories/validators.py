# apps/categories/validators.py
import re

from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _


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
