# apps/cards/models.py
import random
from decimal import Decimal

# Import from accounts (apps/accounts)
from apps.accounts.models import User

# Import from core (backend/core)
from core.models import BaseModel, SoftDeleteMixin
from core.utils import generate_card_number, generate_transaction_id
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class CardBrand(models.TextChoices):
    """Card brand choices"""

    VISA = "visa", _("Visa")
    MASTERCARD = "mastercard", _("Mastercard")
    AMERICAN_EXPRESS = "amex", _("American Express")
    DISCOVER = "discover", _("Discover")
    UNIONPAY = "unionpay", _("UnionPay")
    JCB = "jcb", _("JCB")


class CardType(models.TextChoices):
    """Card type choices"""

    CREDIT = "credit", _("Credit Card")
    DEBIT = "debit", _("Debit Card")
    PREPAID = "prepaid", _("Prepaid Card")
    VIRTUAL = "virtual", _("Virtual Card")
    BUSINESS = "business", _("Business Card")


class CardStatus(models.TextChoices):
    """Card status choices"""

    PENDING = "pending", _("Pending")
    ACTIVE = "active", _("Active")
    INACTIVE = "inactive", _("Inactive")
    BLOCKED = "blocked", _("Blocked")
    EXPIRED = "expired", _("Expired")
    LOST = "lost", _("Lost")
    STOLEN = "stolen", _("Stolen")
    CLOSED = "closed", _("Closed")


class Card(BaseModel, SoftDeleteMixin):
    """
    Main Card model representing a digital or physical card
    """

    # ========== BASIC INFORMATION ==========
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="cards", help_text="Card owner"
    )

    # ========== CARD IDENTIFICATION ==========
    card_number = models.CharField(
        max_length=16, unique=True, db_index=True, help_text="16-digit card number"
    )

    card_brand = models.CharField(
        max_length=20,
        choices=CardBrand.choices,
        default=CardBrand.VISA,
        help_text="Card brand/network",
    )

    card_type = models.CharField(
        max_length=20,
        choices=CardType.choices,
        default=CardType.CREDIT,
        help_text="Type of card",
    )

    status = models.CharField(
        max_length=20,
        choices=CardStatus.choices,
        default=CardStatus.PENDING,
        db_index=True,
        help_text="Current card status",
    )

    # ========== CARD HOLDER INFORMATION ==========
    card_holder_name = models.CharField(
        max_length=100, help_text="Full name on the card"
    )

    expiry_date = models.DateField(help_text="Card expiration date")

    cvv = models.CharField(max_length=4, help_text="Card CVV/CVC code")

    # ========== FINANCIAL INFORMATION ==========
    credit_limit = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0.00,
        validators=[MinValueValidator(0)],
        help_text="Credit limit (for credit cards)",
    )

    available_balance = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0.00,
        validators=[MinValueValidator(0)],
        help_text="Current available balance",
    )

    currency = models.CharField(
        max_length=3,
        default="USD",
        choices=[
            ("USD", "US Dollar"),
            ("EUR", "Euro"),
            ("GBP", "British Pound"),
            ("JPY", "Japanese Yen"),
            ("CAD", "Canadian Dollar"),
            ("AUD", "Australian Dollar"),
        ],
        help_text="Card currency",
    )

    # ========== DAILY LIMITS ==========
    daily_limit = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
        help_text="Maximum daily spending limit",
    )

    daily_spent = models.DecimalField(
        max_digits=15, decimal_places=2, default=0.00, help_text="Amount spent today"
    )

    last_spent_reset = models.DateTimeField(
        default=timezone.now, help_text="Last time daily spending was reset"
    )

    # ========== CARD FEATURES ==========
    is_contactless = models.BooleanField(
        default=True, help_text="Supports contactless payments"
    )

    is_international = models.BooleanField(
        default=True, help_text="Can be used internationally"
    )

    is_virtual = models.BooleanField(
        default=False, help_text="Virtual card (no physical card)"
    )

    # ========== PHYSICAL CARD DETAILS ==========
    physical_card_issued = models.BooleanField(
        default=False, help_text="Has physical card been issued"
    )

    physical_card_shipped_at = models.DateTimeField(
        null=True, blank=True, help_text="When physical card was shipped"
    )

    physical_card_delivered_at = models.DateTimeField(
        null=True, blank=True, help_text="When physical card was delivered"
    )

    tracking_number = models.CharField(
        max_length=100, blank=True, help_text="Delivery tracking number"
    )

    # ========== SECURITY ==========
    last_used_at = models.DateTimeField(
        null=True, blank=True, help_text="Last time card was used"
    )

    last_used_ip = models.GenericIPAddressField(
        null=True, blank=True, help_text="IP address of last usage"
    )

    failed_attempts = models.IntegerField(
        default=0, help_text="Number of failed PIN/authentication attempts"
    )

    locked_until = models.DateTimeField(
        null=True, blank=True, help_text="Card locked until this time"
    )

    # ========== NOTIFICATIONS ==========
    notification_email = models.BooleanField(
        default=True, help_text="Send email notifications"
    )

    notification_sms = models.BooleanField(
        default=True, help_text="Send SMS notifications"
    )

    notification_push = models.BooleanField(
        default=True, help_text="Send push notifications"
    )

    # ========== METADATA ==========
    metadata = models.JSONField(
        default=dict, blank=True, help_text="Additional card metadata"
    )

    class Meta:
        db_table = "cards_card"
        verbose_name = _("Card")
        verbose_name_plural = _("Cards")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["card_number"]),
            models.Index(fields=["user", "status"]),
            models.Index(fields=["card_type", "status"]),
            models.Index(fields=["user", "card_type"]),
        ]

    def __str__(self):
        return f"{self.get_card_brand_display()} •••• {self.card_number[-4:]}"

    def save(self, *args, **kwargs):
        """Auto-generate card number and detect brand if not set"""
        # Auto-generate card number if not set
        if not self.card_number:
            self.card_number = generate_card_number()

        # Auto-detect card brand from number
        if not self.card_brand and self.card_number:
            self.card_brand = self.detect_card_brand()

        # Auto-generate CVV if not set
        if not self.cvv:
            self.cvv = "".join(str(random.randint(0, 9)) for _ in range(3))

        # Reset daily spending if date changed
        if self.last_spent_reset.date() < timezone.now().date():
            self.daily_spent = Decimal("0.00")
            self.last_spent_reset = timezone.now()

        super().save(*args, **kwargs)

    # ========== CARD BRAND DETECTION ==========
    def detect_card_brand(self):
        """Detect card brand from card number"""
        if not self.card_number:
            return CardBrand.VISA

        # Check card brand based on first digits
        if self.card_number.startswith("4"):
            return CardBrand.VISA
        elif self.card_number.startswith(("51", "52", "53", "54", "55")):
            return CardBrand.MASTERCARD
        elif self.card_number.startswith(("34", "37")):
            return CardBrand.AMERICAN_EXPRESS
        elif self.card_number.startswith("6"):
            return CardBrand.DISCOVER
        elif self.card_number.startswith(("62", "81")):
            return CardBrand.UNIONPAY
        elif self.card_number.startswith(("35")):
            return CardBrand.JCB
        else:
            return CardBrand.VISA

    # ========== CARD UTILITY METHODS ==========
    def mask_card_number(self):
        """Return masked card number: **** **** **** 1234"""
        if self.card_number and len(self.card_number) >= 4:
            return f"**** **** **** {self.card_number[-4:]}"
        return "**** **** **** ****"

    def is_expired(self):
        """Check if card is expired"""
        return timezone.now().date() > self.expiry_date

    def is_locked(self):
        """Check if card is locked"""
        if self.locked_until:
            return timezone.now() < self.locked_until
        return False

    def lock_card(self, duration_minutes=30):
        """Lock the card for specified duration"""
        self.locked_until = timezone.now() + timezone.timedelta(
            minutes=duration_minutes
        )
        self.status = CardStatus.BLOCKED
        self.save(update_fields=["locked_until", "status"])

    def unlock_card(self):
        """Unlock the card"""
        self.locked_until = None
        self.status = CardStatus.ACTIVE
        self.save(update_fields=["locked_until", "status"])

    def has_sufficient_balance(self, amount):
        """Check if card has sufficient balance"""
        if self.card_type == CardType.CREDIT:
            return self.available_balance + self.credit_limit >= amount
        else:
            return self.available_balance >= amount

    def has_sufficient_daily_limit(self, amount):
        """Check if daily limit is sufficient"""
        if self.daily_limit:
            return (self.daily_spent + amount) <= self.daily_limit
        return True

    def get_available_credit(self):
        """Get available credit on this card"""
        if self.card_type == CardType.CREDIT:
            return self.credit_limit + self.available_balance
        return self.available_balance

    def get_utilization_ratio(self):
        """Get credit utilization ratio (for credit cards)"""
        if self.card_type == CardType.CREDIT and self.credit_limit > 0:
            used = self.credit_limit - self.available_balance
            return (used / self.credit_limit) * 100
        return 0

    def is_user_owner(self, user):
        """Check if a user owns this card"""
        return self.user == user

    def get_recent_transactions(self, limit=10):
        """Get recent transactions for this card"""
        return self.transactions.select_related("user").order_by("-transaction_date")[
            :limit
        ]

    def get_spending_by_period(self, days=30):
        """Get spending for a specific period"""
        from datetime import timedelta

        start_date = timezone.now() - timedelta(days=days)

        return self.transactions.filter(
            transaction_date__gte=start_date,
            status="completed",
            transaction_type__in=["purchase", "withdrawal"],
        ).aggregate(total=models.Sum("amount"))["total"] or Decimal("0.00")

    def get_user_spending(self, days=30):
        """Get spending by user on this card"""
        return self.get_spending_by_period(days)


class TransactionType(models.TextChoices):
    """Transaction type choices"""

    PURCHASE = "purchase", _("Purchase")
    WITHDRAWAL = "withdrawal", _("Withdrawal")
    DEPOSIT = "deposit", _("Deposit")
    TRANSFER = "transfer", _("Transfer")
    REFUND = "refund", _("Refund")
    FEE = "fee", _("Fee")
    INTEREST = "interest", _("Interest")
    REVERSAL = "reversal", _("Reversal")


class TransactionStatus(models.TextChoices):
    """Transaction status choices"""

    PENDING = "pending", _("Pending")
    PROCESSING = "processing", _("Processing")
    COMPLETED = "completed", _("Completed")
    FAILED = "failed", _("Failed")
    CANCELLED = "cancelled", _("Cancelled")
    REFUNDED = "refunded", _("Refunded")
    DECLINED = "declined", _("Declined")


class TransactionSource(models.TextChoices):
    """Transaction source choices"""

    ONLINE = "online", _("Online")
    POS = "pos", _("Point of Sale")
    ATM = "atm", _("ATM")
    MOBILE = "mobile", _("Mobile App")
    API = "api", _("API")
    MANUAL = "manual", _("Manual")


class CardTransaction(BaseModel):
    """
    Track all transactions made with cards
    """

    # ========== RELATIONSHIPS ==========
    card = models.ForeignKey(
        Card,
        on_delete=models.CASCADE,
        related_name="card_transactions",  # Changed from 'transactions'
        help_text="Card used for this transaction",
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="card_transactions",  # Changed from 'transactions'
    )

    # ========== TRANSACTION DETAILS ==========
    transaction_id = models.CharField(
        max_length=50,
        unique=True,
        default=generate_transaction_id,
        db_index=True,
        help_text="Unique transaction identifier",
    )

    transaction_type = models.CharField(
        max_length=20, choices=TransactionType.choices, db_index=True
    )

    amount = models.DecimalField(
        max_digits=15, decimal_places=2, validators=[MinValueValidator(0.01)]
    )

    currency = models.CharField(max_length=3, default="USD")

    status = models.CharField(
        max_length=20,
        choices=TransactionStatus.choices,
        default=TransactionStatus.PENDING,
        db_index=True,
    )

    source = models.CharField(
        max_length=20,
        choices=TransactionSource.choices,
        default=TransactionSource.ONLINE,
    )

    # ========== MERCHANT INFORMATION ==========
    merchant_name = models.CharField(
        max_length=200, blank=True, help_text="Merchant/recipient name"
    )

    merchant_category = models.CharField(
        max_length=50, blank=True, help_text="Merchant category code"
    )

    merchant_id = models.CharField(
        max_length=100, blank=True, help_text="Merchant identifier"
    )

    # ========== LOCATION ==========
    location = models.CharField(
        max_length=255, blank=True, help_text="Transaction location"
    )

    latitude = models.DecimalField(
        max_digits=10, decimal_places=6, null=True, blank=True
    )

    longitude = models.DecimalField(
        max_digits=10, decimal_places=6, null=True, blank=True
    )

    country_code = models.CharField(
        max_length=2, blank=True, help_text="ISO country code"
    )

    # ========== REFERENCE ==========
    reference_number = models.CharField(
        max_length=100, blank=True, help_text="External reference number"
    )

    authorization_code = models.CharField(
        max_length=50, blank=True, help_text="Authorization code"
    )

    # ========== DATES ==========
    transaction_date = models.DateTimeField(
        default=timezone.now, help_text="Date of transaction"
    )

    completed_date = models.DateTimeField(
        null=True, blank=True, help_text="When transaction was completed"
    )

    # ========== FEES ==========
    processing_fee = models.DecimalField(max_digits=15, decimal_places=2, default=0.00)

    currency_conversion_fee = models.DecimalField(
        max_digits=15, decimal_places=2, default=0.00
    )

    exchange_rate = models.DecimalField(
        max_digits=10, decimal_places=4, null=True, blank=True
    )

    # ========== FRAUD DETECTION ==========
    fraud_score = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Fraud risk score (0-1)",
    )

    is_fraud_review = models.BooleanField(default=False, help_text="Under fraud review")

    fraud_review_notes = models.TextField(blank=True, help_text="Fraud review notes")

    # ========== METADATA ==========
    metadata = models.JSONField(
        default=dict, blank=True, help_text="Additional transaction metadata"
    )

    class Meta:
        db_table = "cards_transaction"
        verbose_name = _("Transaction")
        verbose_name_plural = _("Transactions")
        ordering = ["-transaction_date"]
        indexes = [
            models.Index(fields=["transaction_id"]),
            models.Index(fields=["card", "status"]),
            models.Index(fields=["user", "transaction_date"]),
            models.Index(fields=["transaction_type", "status"]),
            models.Index(fields=["user", "status"]),
        ]

    def __str__(self):
        return (
            f"{self.transaction_type} - {self.amount} {self.currency} ({self.status})"
        )

    def save(self, *args, **kwargs):
        """Update card balance when transaction is completed"""
        if not self.transaction_id:
            self.transaction_id = generate_transaction_id()

        # If transaction is being completed
        if self.status == TransactionStatus.COMPLETED and not self.completed_date:
            self.completed_date = timezone.now()

            # Update card balance based on transaction type
            if self.transaction_type in [
                TransactionType.PURCHASE,
                TransactionType.WITHDRAWAL,
            ]:
                self.card.available_balance -= self.amount
                self.card.last_used_at = timezone.now()
                self.card.save(update_fields=["available_balance", "last_used_at"])

                # Update daily spending
                if self.card.daily_limit:
                    self.card.daily_spent += self.amount
                    self.card.save(update_fields=["daily_spent"])

            elif self.transaction_type in [
                TransactionType.DEPOSIT,
                TransactionType.REFUND,
            ]:
                self.card.available_balance += self.amount
                self.card.save(update_fields=["available_balance"])

        # If transaction is cancelled or failed, reverse balance changes
        elif self.status in [
            TransactionStatus.CANCELLED,
            TransactionStatus.FAILED,
            TransactionStatus.DECLINED,
        ]:
            # Only reverse if it was previously completed
            if self.pk:
                old = CardTransaction.objects.get(pk=self.pk)
                if old.status == TransactionStatus.COMPLETED:
                    # Reverse the transaction
                    if self.transaction_type in [
                        TransactionType.PURCHASE,
                        TransactionType.WITHDRAWAL,
                    ]:
                        self.card.available_balance += self.amount
                        self.card.save(update_fields=["available_balance"])
                    elif self.transaction_type in [
                        TransactionType.DEPOSIT,
                        TransactionType.REFUND,
                    ]:
                        self.card.available_balance -= self.amount
                        self.card.save(update_fields=["available_balance"])

        super().save(*args, **kwargs)

    def get_total_amount(self):
        """Get total amount including fees"""
        return self.amount + self.processing_fee + self.currency_conversion_fee


class RequestType(models.TextChoices):
    """Card request type choices"""

    NEW = "new", _("New Card")
    REPLACEMENT = "replacement", _("Replacement")
    UPGRADE = "upgrade", _("Upgrade")
    ADDITIONAL = "additional", _("Additional Card")


class RequestStatus(models.TextChoices):
    """Card request status choices"""

    PENDING = "pending", _("Pending")
    APPROVED = "approved", _("Approved")
    REJECTED = "rejected", _("Rejected")
    PROCESSING = "processing", _("Processing")
    SHIPPED = "shipped", _("Shipped")
    DELIVERED = "delivered", _("Delivered")
    CANCELLED = "cancelled", _("Cancelled")


class CardRequest(BaseModel):
    """
    Track card issuance and upgrade requests
    """

    # ========== RELATIONSHIPS ==========
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="card_requests"
    )

    # ========== REQUEST DETAILS ==========
    request_type = models.CharField(
        max_length=20, choices=RequestType.choices, default=RequestType.NEW
    )

    card_type = models.CharField(
        max_length=20, choices=CardType.choices, default=CardType.CREDIT
    )

    status = models.CharField(
        max_length=20,
        choices=RequestStatus.choices,
        default=RequestStatus.PENDING,
        db_index=True,
    )

    # ========== PERSONAL INFORMATION ==========
    full_name = models.CharField(max_length=100, help_text="Full name for the card")

    shipping_address = models.TextField(help_text="Shipping address for physical card")

    phone_number = models.CharField(max_length=15, help_text="Contact phone number")

    # ========== ADDITIONAL INFORMATION ==========
    preferred_design = models.CharField(
        max_length=50, blank=True, help_text="Card design preference"
    )

    notes = models.TextField(blank=True, help_text="Additional notes")

    # ========== DOCUMENTS ==========
    id_document = models.FileField(
        upload_to="card_requests/documents/%Y/%m/%d/",
        null=True,
        blank=True,
        help_text="Identification document",
    )

    proof_of_address = models.FileField(
        upload_to="card_requests/documents/%Y/%m/%d/",
        null=True,
        blank=True,
        help_text="Proof of address document",
    )

    # ========== PROCESSING ==========
    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_requests",
        help_text="Staff who approved the request",
    )

    approved_date = models.DateTimeField(
        null=True, blank=True, help_text="When request was approved"
    )

    rejection_reason = models.TextField(blank=True, help_text="Reason for rejection")

    rejected_date = models.DateTimeField(
        null=True, blank=True, help_text="When request was rejected"
    )

    # ========== SHIPPING ==========
    tracking_number = models.CharField(
        max_length=100, blank=True, help_text="Shipping tracking number"
    )

    shipped_date = models.DateTimeField(
        null=True, blank=True, help_text="When card was shipped"
    )

    delivered_date = models.DateTimeField(
        null=True, blank=True, help_text="When card was delivered"
    )

    expected_delivery_date = models.DateField(
        null=True, blank=True, help_text="Expected delivery date"
    )

    # ========== METADATA ==========
    metadata = models.JSONField(
        default=dict, blank=True, help_text="Additional request metadata"
    )

    class Meta:
        db_table = "cards_request"
        verbose_name = _("Card Request")
        verbose_name_plural = _("Card Requests")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "status"]),
            models.Index(fields=["request_type", "status"]),
            models.Index(fields=["user", "request_type"]),
        ]

    def __str__(self):
        return f"{self.user.email} - {self.get_request_type_display()} ({self.status})"

    def approve(self, admin_user):
        """Approve the card request"""
        self.status = RequestStatus.APPROVED
        self.approved_by = admin_user
        self.approved_date = timezone.now()
        self.save()

    def reject(self, reason):
        """Reject the card request"""
        self.status = RequestStatus.REJECTED
        self.rejection_reason = reason
        self.rejected_date = timezone.now()
        self.save()

    def ship(self, tracking_number):
        """Ship the physical card"""
        self.status = RequestStatus.SHIPPED
        self.tracking_number = tracking_number
        self.shipped_date = timezone.now()
        self.save()

    def deliver(self):
        """Mark card as delivered"""
        self.status = RequestStatus.DELIVERED
        self.delivered_date = timezone.now()
        self.save()

    def cancel(self):
        """Cancel the request"""
        if self.status not in [RequestStatus.DELIVERED, RequestStatus.CANCELLED]:
            self.status = RequestStatus.CANCELLED
            self.save()


class FeeType(models.TextChoices):
    """Fee type choices"""

    ANNUAL = "annual", _("Annual Fee")
    TRANSACTION = "transaction", _("Transaction Fee")
    ATM = "atm", _("ATM Fee")
    FOREIGN = "foreign", _("Foreign Transaction Fee")
    OVERDRAFT = "overdraft", _("Overdraft Fee")
    LATE = "late", _("Late Payment Fee")
    REPLACEMENT = "replacement", _("Replacement Fee")


class CardFee(BaseModel):
    """
    Manage card fees and charges
    """

    # ========== RELATIONSHIPS ==========
    card = models.ForeignKey(Card, on_delete=models.CASCADE, related_name="fees")

    # ========== FEE DETAILS ==========
    fee_type = models.CharField(max_length=20, choices=FeeType.choices)

    amount = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(0)]
    )

    currency = models.CharField(max_length=3, default="USD")

    is_percentage = models.BooleanField(
        default=False, help_text="Is this a percentage-based fee?"
    )

    percentage_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )

    # ========== VALIDITY PERIOD ==========
    applies_from = models.DateField()
    applies_until = models.DateField(null=True, blank=True)

    # ========== DESCRIPTION ==========
    description = models.CharField(max_length=255)

    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "cards_fee"
        verbose_name = _("Card Fee")
        verbose_name_plural = _("Card Fees")
        ordering = ["fee_type"]
        indexes = [
            models.Index(fields=["card", "fee_type"]),
            models.Index(fields=["card", "is_active"]),
        ]

    def __str__(self):
        if self.is_percentage:
            return f"{self.get_fee_type_display()} - {self.percentage_rate}% of transaction"
        return f"{self.get_fee_type_display()} - {self.amount} {self.currency}"

    def calculate_fee(self, amount):
        """Calculate fee based on amount"""
        if self.is_percentage and self.percentage_rate:
            return (amount * self.percentage_rate) / 100
        return self.amount

    def is_applicable(self, date=None):
        """Check if fee is applicable on a given date"""
        if not self.is_active:
            return False

        check_date = date or timezone.now().date()

        if self.applies_from and check_date < self.applies_from:
            return False

        if self.applies_until and check_date > self.applies_until:
            return False

        return True
