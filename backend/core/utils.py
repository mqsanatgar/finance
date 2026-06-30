# apps/core/utils.py
import random
import re
from datetime import datetime, timedelta

from django.utils.crypto import get_random_string


def generate_card_number():
    """Generate a valid 16-digit card number"""
    return "".join([str(random.randint(0, 9)) for _ in range(16)])


def generate_transaction_id():
    """Generate a unique transaction ID"""
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    random_part = get_random_string(
        6, allowed_chars="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    )
    return f"TXN-{timestamp}-{random_part}"


def validate_phone_number(phone):
    """Validate phone number format"""
    pattern = r"^\+?1?\d{9,15}$"
    return re.match(pattern, phone) is not None


def mask_sensitive_data(data, start=0, end=-4, mask_char="*"):
    """Mask sensitive data like card numbers, emails, etc."""
    if not data:
        return data
    if end < 0:
        end = len(data) + end
    visible_part = data[end:] if end < len(data) else ""
    masked_length = len(data) - len(visible_part)
    return mask_char * masked_length + visible_part


def calculate_expiry_date(months=36):
    """Calculate card expiry date (default 3 years)"""
    return datetime.now().date() + timedelta(days=months * 30)


def format_currency(amount, currency="USD"):
    """Format currency for display"""
    from django.utils.formats import number_format

    return f"{currency} {number_format(amount, decimal_pos=2)}"
