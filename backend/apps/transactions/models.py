# apps/transactions/models.py

# Import from accounts (apps/accounts)
from apps.accounts.models import User

# Import from cards (apps/cards)
from apps.cards.models import Card

# Import from categories (apps/categories)
from apps.categories.models import Category

# Import from core (backend/core)
from core.models import BaseModel, SoftDeleteMixin
from core.utils import generate_transaction_id
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class TransactionType(models.TextChoices):
    """Transaction type choices"""

    INCOME = "income", _("Income")
    EXPENSE = "expense", _("Expense")
    TRANSFER = "transfer", _("Transfer")
    SAVINGS = "savings", _("Savings")
    INVESTMENT = "investment", _("Investment")


class TransactionStatus(models.TextChoices):
    """Transaction status choices"""

    PENDING = "pending", _("Pending")
    PROCESSING = "processing", _("Processing")
    COMPLETED = "completed", _("Completed")
    FAILED = "failed", _("Failed")
    CANCELLED = "cancelled", _("Cancelled")
    REFUNDED = "refunded", _("Refunded")
    DECLINED = "declined", _("Declined")
    SCHEDULED = "scheduled", _("Scheduled")


class PaymentMethod(models.TextChoices):
    """Payment method choices"""

    CARD = "card", _("Card")
    BANK_TRANSFER = "bank_transfer", _("Bank Transfer")
    CASH = "cash", _("Cash")
    CHEQUE = "cheque", _("Cheque")
    DIGITAL_WALLET = "digital_wallet", _("Digital Wallet")
    CRYPTO = "crypto", _("Cryptocurrency")
    OTHER = "other", _("Other")


class RecurringFrequency(models.TextChoices):
    """Recurring transaction frequency"""

    DAILY = "daily", _("Daily")
    WEEKLY = "weekly", _("Weekly")
    BIWEEKLY = "biweekly", _("Bi-weekly")
    MONTHLY = "monthly", _("Monthly")
    QUARTERLY = "quarterly", _("Quarterly")
    YEARLY = "yearly", _("Yearly")
    CUSTOM = "custom", _("Custom")


class Transaction(BaseModel, SoftDeleteMixin):
    """
    Main Transaction model for tracking all financial transactions
    """

    # ========== RELATIONSHIPS ==========
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="transactions",  # This is fine
        help_text="User who made the transaction",
    )

    card = models.ForeignKey(
        Card,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="app_transactions",  # Changed from 'transactions'
        help_text="Card used for the transaction (if any)",
    )

    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transactions",
        help_text="Category of the transaction",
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
        max_length=20,
        choices=TransactionType.choices,
        db_index=True,
        help_text="Type of transaction",
    )

    amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(0.01)],
        help_text="Transaction amount",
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
            ("CHF", "Swiss Franc"),
            ("CNY", "Chinese Yuan"),
            ("INR", "Indian Rupee"),
        ],
        help_text="Transaction currency",
    )

    status = models.CharField(
        max_length=20,
        choices=TransactionStatus.choices,
        default=TransactionStatus.PENDING,
        db_index=True,
        help_text="Transaction status",
    )

    # ========== DESCRIPTION & NOTES ==========
    description = models.TextField(blank=True, help_text="Transaction description")

    notes = models.TextField(blank=True, help_text="Additional notes")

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

    # ========== PAYMENT INFORMATION ==========
    payment_method = models.CharField(
        max_length=20,
        choices=PaymentMethod.choices,
        default=PaymentMethod.CARD,
        help_text="Payment method used",
    )

    reference_number = models.CharField(
        max_length=100, blank=True, help_text="External reference number"
    )

    authorization_code = models.CharField(
        max_length=50, blank=True, help_text="Authorization code"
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

    # ========== DATES ==========
    transaction_date = models.DateTimeField(
        default=timezone.now, db_index=True, help_text="Date of transaction"
    )

    completed_date = models.DateTimeField(
        null=True, blank=True, help_text="When transaction was completed"
    )

    # ========== RECURRING TRANSACTIONS ==========
    is_recurring = models.BooleanField(
        default=False, help_text="Is this a recurring transaction?"
    )

    recurring_frequency = models.CharField(
        max_length=20,
        choices=RecurringFrequency.choices,
        null=True,
        blank=True,
        help_text="Recurring frequency",
    )

    recurring_end_date = models.DateTimeField(
        null=True, blank=True, help_text="When recurring transactions should end"
    )

    recurring_next_date = models.DateTimeField(
        null=True, blank=True, help_text="Next scheduled recurring transaction date"
    )

    parent_transaction = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="child_transactions",
        help_text="Parent transaction for recurring or linked transactions",
    )

    # ========== TAGS ==========
    tags = models.JSONField(
        default=list, blank=True, help_text="Tags for categorizing transactions"
    )

    # ========== ATTACHMENTS ==========
    attachments = models.JSONField(
        default=list, blank=True, help_text="List of attachment URLs"
    )

    # ========== METADATA ==========
    metadata = models.JSONField(
        default=dict, blank=True, help_text="Additional transaction metadata"
    )

    class Meta:
        db_table = "transactions_transaction"
        verbose_name = _("Transaction")
        verbose_name_plural = _("Transactions")
        ordering = ["-transaction_date"]
        indexes = [
            models.Index(fields=["transaction_id"]),
            models.Index(fields=["user", "transaction_date"]),
            models.Index(fields=["user", "transaction_type"]),
            models.Index(fields=["user", "category"]),
            models.Index(fields=["user", "status"]),
            models.Index(fields=["user", "transaction_type", "status"]),
            models.Index(fields=["user", "card"]),
        ]

    def __str__(self):
        return (
            f"{self.transaction_type} - {self.amount} {self.currency} ({self.status})"
        )

    def save(self, *args, **kwargs):
        """Auto-generate transaction ID and handle recurring logic"""
        if not self.transaction_id:
            self.transaction_id = generate_transaction_id()

        # Update card balance if transaction is completed
        if self.status == TransactionStatus.COMPLETED and not self.completed_date:
            self.completed_date = timezone.now()
            self._update_card_balance()

        # If this is a recurring transaction, schedule the next one
        if self.is_recurring and self.status == TransactionStatus.COMPLETED:
            self._schedule_next_recurring()

        super().save(*args, **kwargs)

    def _update_card_balance(self):
        """Update card balance based on transaction type"""
        if not self.card:
            return

        if self.transaction_type in [TransactionType.EXPENSE, TransactionType.TRANSFER]:
            self.card.available_balance -= self.amount
            self.card.save(update_fields=["available_balance"])
        elif self.transaction_type in [TransactionType.INCOME, TransactionType.SAVINGS]:
            self.card.available_balance += self.amount
            self.card.save(update_fields=["available_balance"])

    def _schedule_next_recurring(self):
        """Schedule the next recurring transaction"""
        if not self.is_recurring or not self.recurring_frequency:
            return

        if self.recurring_end_date and timezone.now() >= self.recurring_end_date:
            return

        # Calculate next date based on frequency
        from datetime import timedelta

        from dateutil.relativedelta import relativedelta

        next_date = self.transaction_date

        if self.recurring_frequency == RecurringFrequency.DAILY:
            next_date += timedelta(days=1)
        elif self.recurring_frequency == RecurringFrequency.WEEKLY:
            next_date += timedelta(weeks=1)
        elif self.recurring_frequency == RecurringFrequency.BIWEEKLY:
            next_date += timedelta(weeks=2)
        elif self.recurring_frequency == RecurringFrequency.MONTHLY:
            next_date += relativedelta(months=1)
        elif self.recurring_frequency == RecurringFrequency.QUARTERLY:
            next_date += relativedelta(months=3)
        elif self.recurring_frequency == RecurringFrequency.YEARLY:
            next_date += relativedelta(years=1)
        else:
            return

        # Check if we should schedule the next one
        if not self.recurring_end_date or next_date <= self.recurring_end_date:
            # Create the next recurring transaction
            next_transaction = Transaction.objects.create(
                user=self.user,
                card=self.card,
                category=self.category,
                transaction_type=self.transaction_type,
                amount=self.amount,
                currency=self.currency,
                description=f"Recurring: {self.description}",
                merchant_name=self.merchant_name,
                payment_method=self.payment_method,
                is_recurring=True,
                recurring_frequency=self.recurring_frequency,
                recurring_end_date=self.recurring_end_date,
                recurring_next_date=next_date,
                parent_transaction=self,
                status=TransactionStatus.SCHEDULED,
                transaction_date=next_date,
                tags=self.tags,
            )
            # Update next date
            self.recurring_next_date = next_date
            self.save(update_fields=["recurring_next_date"])

    def get_total_amount(self):
        """Get total amount including any fees"""
        return self.amount

    def is_completed(self):
        """Check if transaction is completed"""
        return self.status == TransactionStatus.COMPLETED

    def is_pending(self):
        """Check if transaction is pending"""
        return self.status == TransactionStatus.PENDING

    def is_cancelled(self):
        """Check if transaction is cancelled"""
        return self.status == TransactionStatus.CANCELLED

    def cancel(self):
        """Cancel the transaction"""
        if self.status not in [
            TransactionStatus.COMPLETED,
            TransactionStatus.CANCELLED,
        ]:
            self.status = TransactionStatus.CANCELLED
            self.save()

    def refund(self):
        """Refund the transaction"""
        if self.status == TransactionStatus.COMPLETED:
            self.status = TransactionStatus.REFUNDED
            self.save()
            # Create refund transaction
            refund = Transaction.objects.create(
                user=self.user,
                card=self.card,
                category=self.category,
                transaction_type=TransactionType.INCOME,
                amount=self.amount,
                currency=self.currency,
                description=f"Refund for {self.transaction_id}",
                merchant_name=self.merchant_name,
                payment_method=self.payment_method,
                parent_transaction=self,
                status=TransactionStatus.COMPLETED,
            )
            return refund
        return None


class TransactionAttachment(BaseModel):
    """
    Attachments for transactions
    """

    transaction = models.ForeignKey(
        Transaction, on_delete=models.CASCADE, related_name="attachment_set"
    )

    file = models.FileField(upload_to="transactions/attachments/%Y/%m/%d/")

    file_name = models.CharField(max_length=255, help_text="Original file name")

    file_type = models.CharField(
        max_length=100, blank=True, help_text="MIME type of the file"
    )

    file_size = models.IntegerField(default=0, help_text="File size in bytes")

    description = models.CharField(
        max_length=255, blank=True, help_text="File description"
    )

    metadata = models.JSONField(
        default=dict, blank=True, help_text="Additional attachment metadata"
    )

    class Meta:
        db_table = "transactions_attachment"
        verbose_name = _("Transaction Attachment")
        verbose_name_plural = _("Transaction Attachments")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.file_name} - {self.transaction.transaction_id}"


class TransactionNote(BaseModel):
    """
    Notes and comments on transactions
    """

    transaction = models.ForeignKey(
        Transaction, on_delete=models.CASCADE, related_name="notes_set"
    )

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="transaction_notes"
    )

    content = models.TextField()
    is_private = models.BooleanField(
        default=True, help_text="Is this note private to the user?"
    )

    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "transactions_note"
        verbose_name = _("Transaction Note")
        verbose_name_plural = _("Transaction Notes")
        ordering = ["-created_at"]

    def __str__(self):
        return f"Note for {self.transaction.transaction_id} by {self.user.email[:20]}"


class TransactionSplit(BaseModel):
    """
    Split a single transaction across multiple categories
    """

    transaction = models.ForeignKey(
        Transaction, on_delete=models.CASCADE, related_name="splits"
    )

    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name="transaction_splits"
    )

    amount = models.DecimalField(
        max_digits=15, decimal_places=2, validators=[MinValueValidator(0.01)]
    )

    percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )

    description = models.CharField(
        max_length=255, blank=True, help_text="Description for this split"
    )

    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "transactions_split"
        verbose_name = _("Transaction Split")
        verbose_name_plural = _("Transaction Splits")
        ordering = ["-created_at"]

    def __str__(self):
        return (
            f"{self.transaction.transaction_id} - {self.category.name}: {self.amount}"
        )


class RecurringTransaction(BaseModel):
    """
    Manage recurring transaction schedules
    """

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="recurring_transactions"
    )

    name = models.CharField(
        max_length=200, help_text="Name of the recurring transaction"
    )

    description = models.TextField(blank=True, help_text="Description")

    transaction_type = models.CharField(max_length=20, choices=TransactionType.choices)

    amount = models.DecimalField(
        max_digits=15, decimal_places=2, validators=[MinValueValidator(0.01)]
    )

    currency = models.CharField(max_length=3, default="USD")

    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="recurring_transactions",
    )

    card = models.ForeignKey(
        Card,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="recurring_transactions",
    )

    frequency = models.CharField(max_length=20, choices=RecurringFrequency.choices)

    start_date = models.DateTimeField()
    end_date = models.DateTimeField(
        null=True, blank=True, help_text="When recurring should end"
    )

    next_date = models.DateTimeField(help_text="Next scheduled date")

    last_processed = models.DateTimeField(null=True, blank=True)

    is_active = models.BooleanField(default=True)

    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "transactions_recurring"
        verbose_name = _("Recurring Transaction")
        verbose_name_plural = _("Recurring Transactions")
        ordering = ["next_date"]

    def __str__(self):
        return f"{self.name} - {self.amount} {self.currency} ({self.frequency})"

    def process(self):
        """Process the recurring transaction and schedule next"""
        if not self.is_active:
            return None

        # Create the transaction
        transaction = Transaction.objects.create(
            user=self.user,
            card=self.card,
            category=self.category,
            transaction_type=self.transaction_type,
            amount=self.amount,
            currency=self.currency,
            description=self.name,
            is_recurring=True,
            recurring_frequency=self.frequency,
            recurring_end_date=self.end_date,
            status=TransactionStatus.PENDING,
            transaction_date=timezone.now(),
        )

        # Update next date
        from datetime import timedelta

        from dateutil.relativedelta import relativedelta

        if self.frequency == RecurringFrequency.DAILY:
            self.next_date += timedelta(days=1)
        elif self.frequency == RecurringFrequency.WEEKLY:
            self.next_date += timedelta(weeks=1)
        elif self.frequency == RecurringFrequency.BIWEEKLY:
            self.next_date += timedelta(weeks=2)
        elif self.frequency == RecurringFrequency.MONTHLY:
            self.next_date += relativedelta(months=1)
        elif self.frequency == RecurringFrequency.QUARTERLY:
            self.next_date += relativedelta(months=3)
        elif self.frequency == RecurringFrequency.YEARLY:
            self.next_date += relativedelta(years=1)

        self.last_processed = timezone.now()
        self.save()

        return transaction


class BudgetAlert(BaseModel):
    """
    Track budget alerts and notifications
    """

    class AlertType(models.TextChoices):
        BUDGET_EXCEEDED = "budget_exceeded", _("Budget Exceeded")
        BUDGET_WARNING = "budget_warning", _("Budget Warning")
        BUDGET_RESET = "budget_reset", _("Budget Reset")
        SPENDING_LIMIT = "spending_limit", _("Spending Limit")

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="budget_alerts"
    )

    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name="budget_alerts",
        null=True,
        blank=True,
    )

    alert_type = models.CharField(max_length=20, choices=AlertType.choices)

    message = models.TextField()
    data = models.JSONField(default=dict, blank=True, help_text="Additional alert data")

    is_read = models.BooleanField(default=False)

    is_dismissed = models.BooleanField(default=False)

    sent_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "transactions_budget_alert"
        verbose_name = _("Budget Alert")
        verbose_name_plural = _("Budget Alerts")
        ordering = ["-sent_at"]

    def __str__(self):
        return f"{self.get_alert_type_display()} for {self.user.email}"
