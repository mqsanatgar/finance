# apps/transactions/serializers.py
from decimal import Decimal

from apps.accounts.serializers import UserSerializer
from apps.cards.serializers import CardListSerializer
from apps.categories.serializers import CategorySerializer
from django.db.models import Sum
from django.utils import timezone
from rest_framework import serializers

from .models import (
    BudgetAlert,
    PaymentMethod,
    RecurringFrequency,
    RecurringTransaction,
    Transaction,
    TransactionAttachment,
    TransactionNote,
    TransactionSplit,
    TransactionStatus,
    TransactionType,
)

# ============================================================================
# TRANSACTION SERIALIZERS
# ============================================================================


class TransactionSerializer(serializers.ModelSerializer):
    """
    Main Transaction serializer with all fields and computed properties
    """

    user = UserSerializer(read_only=True)
    card = CardListSerializer(read_only=True)
    category = CategorySerializer(read_only=True)

    # Computed fields
    total_amount = serializers.SerializerMethodField()
    is_completed = serializers.SerializerMethodField()
    is_pending = serializers.SerializerMethodField()
    is_cancelled = serializers.SerializerMethodField()

    # Display fields
    transaction_type_display = serializers.SerializerMethodField()
    status_display = serializers.SerializerMethodField()
    payment_method_display = serializers.SerializerMethodField()
    recurring_frequency_display = serializers.SerializerMethodField()

    # Additional info
    category_name = serializers.SerializerMethodField()
    card_masked = serializers.SerializerMethodField()
    days_ago = serializers.SerializerMethodField()

    class Meta:
        model = Transaction
        fields = [
            # IDs
            "id",
            "transaction_id",
            # Relationships
            "user",
            "card",
            "card_masked",
            "category",
            "category_name",
            # Transaction details
            "transaction_type",
            "transaction_type_display",
            "amount",
            "currency",
            "status",
            "status_display",
            "description",
            "notes",
            # Merchant
            "merchant_name",
            "merchant_category",
            "merchant_id",
            # Payment
            "payment_method",
            "payment_method_display",
            "reference_number",
            "authorization_code",
            # Location
            "location",
            "latitude",
            "longitude",
            "country_code",
            # Dates
            "transaction_date",
            "completed_date",
            "days_ago",
            # Recurring
            "is_recurring",
            "recurring_frequency",
            "recurring_frequency_display",
            "recurring_end_date",
            "recurring_next_date",
            "parent_transaction",
            # Tags & Attachments
            "tags",
            "attachments",
            # Computed
            "total_amount",
            "is_completed",
            "is_pending",
            "is_cancelled",
            # Metadata
            "metadata",
            # Timestamps
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "transaction_id",
            "user",
            "total_amount",
            "is_completed",
            "is_pending",
            "is_cancelled",
            "days_ago",
            "category_name",
            "card_masked",
            "created_at",
            "updated_at",
        ]

    def get_total_amount(self, obj):
        """Get total amount including fees"""
        return obj.get_total_amount()

    def get_is_completed(self, obj):
        """Check if transaction is completed"""
        return obj.is_completed()

    def get_is_pending(self, obj):
        """Check if transaction is pending"""
        return obj.is_pending()

    def get_is_cancelled(self, obj):
        """Check if transaction is cancelled"""
        return obj.is_cancelled()

    def get_transaction_type_display(self, obj):
        """Get transaction type display name"""
        return obj.get_transaction_type_display()

    def get_status_display(self, obj):
        """Get status display name"""
        return obj.get_status_display()

    def get_payment_method_display(self, obj):
        """Get payment method display name"""
        return obj.get_payment_method_display()

    def get_recurring_frequency_display(self, obj):
        """Get recurring frequency display name"""
        return (
            obj.get_recurring_frequency_display() if obj.recurring_frequency else None
        )

    def get_category_name(self, obj):
        """Get category name"""
        return obj.category.name if obj.category else "Uncategorized"

    def get_card_masked(self, obj):
        """Get masked card number"""
        return obj.card.mask_card_number() if obj.card else None

    def get_days_ago(self, obj):
        """Get days since transaction"""
        if obj.transaction_date:
            delta = timezone.now() - obj.transaction_date
            return delta.days
        return None


class TransactionListSerializer(serializers.ModelSerializer):
    """
    Lightweight Transaction serializer for list views
    """

    category_name = serializers.SerializerMethodField()
    card_masked = serializers.SerializerMethodField()
    transaction_type_display = serializers.SerializerMethodField()
    status_display = serializers.SerializerMethodField()
    days_ago = serializers.SerializerMethodField()

    class Meta:
        model = Transaction
        fields = [
            "id",
            "transaction_id",
            "transaction_type",
            "transaction_type_display",
            "amount",
            "currency",
            "status",
            "status_display",
            "description",
            "merchant_name",
            "category_name",
            "card_masked",
            "transaction_date",
            "days_ago",
        ]

    def get_category_name(self, obj):
        return obj.category.name if obj.category else "Uncategorized"

    def get_card_masked(self, obj):
        return obj.card.mask_card_number() if obj.card else None

    def get_transaction_type_display(self, obj):
        return obj.get_transaction_type_display()

    def get_status_display(self, obj):
        return obj.get_status_display()

    def get_days_ago(self, obj):
        if obj.transaction_date:
            delta = timezone.now() - obj.transaction_date
            return delta.days
        return None


class TransactionCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating transactions
    """

    class Meta:
        model = Transaction
        fields = [
            "card",
            "category",
            "transaction_type",
            "amount",
            "currency",
            "description",
            "notes",
            "merchant_name",
            "merchant_category",
            "merchant_id",
            "payment_method",
            "reference_number",
            "authorization_code",
            "location",
            "latitude",
            "longitude",
            "country_code",
            "transaction_date",
            "is_recurring",
            "recurring_frequency",
            "recurring_end_date",
            "tags",
            "metadata",
        ]

    def validate(self, data):
        """Validate transaction creation"""
        request = self.context.get("request")
        user = request.user if request else None

        # Check if card belongs to user
        if data.get("card"):
            card = data["card"]
            if card.user != user:
                raise serializers.ValidationError(
                    {"card": "Card does not belong to this user"}
                )

            # Check if card is active
            from apps.cards.models import CardStatus

            if card.status != CardStatus.ACTIVE:
                raise serializers.ValidationError(
                    {
                        "card": f"Card is not active. Current status: {card.get_status_display()}"
                    }
                )

            # Check if card is expired
            if card.is_expired():
                raise serializers.ValidationError({"card": "Card has expired"})

        # Check if category belongs to user or is system
        if data.get("category"):
            category = data["category"]
            if category.user and category.user != user:
                raise serializers.ValidationError(
                    {"category": "Category does not belong to this user"}
                )

        # Validate amount
        if data.get("amount", 0) <= 0:
            raise serializers.ValidationError(
                {"amount": "Amount must be greater than zero"}
            )

        # Validate recurring transaction
        if data.get("is_recurring"):
            if not data.get("recurring_frequency"):
                raise serializers.ValidationError(
                    {
                        "recurring_frequency": "Recurring frequency is required for recurring transactions"
                    }
                )

        # Validate date
        if data.get("transaction_date") and data["transaction_date"] > timezone.now():
            raise serializers.ValidationError(
                {"transaction_date": "Transaction date cannot be in the future"}
            )

        return data

    def create(self, validated_data):
        """Create transaction with user"""
        validated_data["user"] = self.context["request"].user
        return super().create(validated_data)


class TransactionUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating transactions
    """

    class Meta:
        model = Transaction
        fields = [
            "category",
            "description",
            "notes",
            "merchant_name",
            "merchant_category",
            "merchant_id",
            "location",
            "latitude",
            "longitude",
            "country_code",
            "tags",
            "metadata",
        ]

    def validate_category(self, value):
        """Validate category belongs to user"""
        if value and value.user and value.user != self.context["request"].user:
            raise serializers.ValidationError("Category does not belong to this user")
        return value


class TransactionStatusUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating transaction status
    """

    class Meta:
        model = Transaction
        fields = ["status"]

    def validate_status(self, value):
        """Validate status transition"""
        if self.instance:
            valid_transitions = {
                TransactionStatus.PENDING: [
                    TransactionStatus.PROCESSING,
                    TransactionStatus.COMPLETED,
                    TransactionStatus.FAILED,
                    TransactionStatus.CANCELLED,
                    TransactionStatus.DECLINED,
                ],
                TransactionStatus.PROCESSING: [
                    TransactionStatus.COMPLETED,
                    TransactionStatus.FAILED,
                    TransactionStatus.CANCELLED,
                ],
                TransactionStatus.COMPLETED: [TransactionStatus.REFUNDED],
                TransactionStatus.FAILED: [],
                TransactionStatus.CANCELLED: [],
                TransactionStatus.REFUNDED: [],
                TransactionStatus.DECLINED: [],
                TransactionStatus.SCHEDULED: [
                    TransactionStatus.PENDING,
                    TransactionStatus.CANCELLED,
                ],
            }
            current_status = self.instance.status
            if value not in valid_transitions.get(current_status, []):
                raise serializers.ValidationError(
                    f"Cannot transition from {self.instance.get_status_display()} to {dict(TransactionStatus.choices).get(value)}"
                )
        return value


# ============================================================================
# TRANSACTION SPLIT SERIALIZERS
# ============================================================================


class TransactionSplitSerializer(serializers.ModelSerializer):
    """
    Transaction Split serializer
    """

    category = CategorySerializer(read_only=True)
    category_name = serializers.SerializerMethodField()
    percentage_display = serializers.SerializerMethodField()

    class Meta:
        model = TransactionSplit
        fields = [
            "id",
            "transaction",
            "category",
            "category_name",
            "amount",
            "percentage",
            "percentage_display",
            "description",
            "metadata",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def get_category_name(self, obj):
        return obj.category.name if obj.category else "Uncategorized"

    def get_percentage_display(self, obj):
        return f"{obj.percentage}%" if obj.percentage else None


class TransactionSplitCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating transaction splits
    """

    class Meta:
        model = TransactionSplit
        fields = ["category", "amount", "percentage", "description", "metadata"]

    def validate(self, data):
        """Validate split data"""
        transaction = self.context.get("transaction")

        if not transaction:
            raise serializers.ValidationError("Transaction is required")

        # Check if category belongs to user
        category = data.get("category")
        if category and category.user and category.user != self.context["request"].user:
            raise serializers.ValidationError(
                {"category": "Category does not belong to this user"}
            )

        # Check if total split amount exceeds transaction amount
        existing_splits = TransactionSplit.objects.filter(
            transaction=transaction
        ).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")

        new_total = existing_splits + data.get("amount", 0)
        if new_total > transaction.amount:
            raise serializers.ValidationError(
                {
                    "amount": f"Split total ({new_total}) exceeds transaction amount ({transaction.amount})"
                }
            )

        # Validate percentage if provided
        if data.get("percentage"):
            if data["percentage"] < 0 or data["percentage"] > 100:
                raise serializers.ValidationError(
                    {"percentage": "Percentage must be between 0 and 100"}
                )

        return data


# ============================================================================
# TRANSACTION ATTACHMENT SERIALIZERS
# ============================================================================


class TransactionAttachmentSerializer(serializers.ModelSerializer):
    """
    Transaction Attachment serializer
    """

    file_url = serializers.SerializerMethodField()
    file_size_display = serializers.SerializerMethodField()

    class Meta:
        model = TransactionAttachment
        fields = [
            "id",
            "transaction",
            "file",
            "file_url",
            "file_name",
            "file_type",
            "file_size",
            "file_size_display",
            "description",
            "metadata",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def get_file_url(self, obj):
        """Get file URL"""
        if obj.file:
            return obj.file.url
        return None

    def get_file_size_display(self, obj):
        """Get human-readable file size"""
        if obj.file_size:
            for unit in ["B", "KB", "MB", "GB"]:
                if obj.file_size < 1024:
                    return f"{obj.file_size:.2f} {unit}"
                obj.file_size /= 1024
        return "0 B"


class TransactionAttachmentCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating transaction attachments
    """

    class Meta:
        model = TransactionAttachment
        fields = ["file", "file_name", "file_type", "description", "metadata"]

    def validate_file(self, value):
        """Validate file"""
        # Check file size (max 5MB)
        if value.size > 5 * 1024 * 1024:
            raise serializers.ValidationError("File size cannot exceed 5MB")

        # Check file type
        allowed_types = [
            "image/jpeg",
            "image/png",
            "image/gif",
            "image/webp",
            "application/pdf",
            "application/msword",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "application/vnd.ms-excel",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "text/plain",
            "text/csv",
        ]
        if value.content_type not in allowed_types:
            raise serializers.ValidationError(
                f"File type {value.content_type} is not allowed"
            )

        return value

    def create(self, validated_data):
        """Create attachment with transaction"""
        validated_data["transaction"] = self.context.get("transaction")
        validated_data["file_size"] = validated_data["file"].size
        return super().create(validated_data)


# ============================================================================
# TRANSACTION NOTE SERIALIZERS
# ============================================================================


class TransactionNoteSerializer(serializers.ModelSerializer):
    """
    Transaction Note serializer
    """

    user = UserSerializer(read_only=True)
    user_email = serializers.SerializerMethodField()

    class Meta:
        model = TransactionNote
        fields = [
            "id",
            "transaction",
            "user",
            "user_email",
            "content",
            "is_private",
            "metadata",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "user", "created_at", "updated_at"]

    def get_user_email(self, obj):
        return obj.user.email if obj.user else None


class TransactionNoteCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating transaction notes
    """

    class Meta:
        model = TransactionNote
        fields = ["content", "is_private", "metadata"]

    def create(self, validated_data):
        """Create note with user and transaction"""
        validated_data["user"] = self.context["request"].user
        validated_data["transaction"] = self.context.get("transaction")
        return super().create(validated_data)


# ============================================================================
# RECURRING TRANSACTION SERIALIZERS
# ============================================================================


class RecurringTransactionSerializer(serializers.ModelSerializer):
    """
    Recurring Transaction serializer
    """

    user = UserSerializer(read_only=True)
    card = CardListSerializer(read_only=True)
    category = CategorySerializer(read_only=True)

    frequency_display = serializers.SerializerMethodField()
    transaction_type_display = serializers.SerializerMethodField()
    is_active_display = serializers.SerializerMethodField()
    next_date_formatted = serializers.SerializerMethodField()
    days_until_next = serializers.SerializerMethodField()

    class Meta:
        model = RecurringTransaction
        fields = [
            "id",
            "user",
            "name",
            "description",
            "transaction_type",
            "transaction_type_display",
            "amount",
            "currency",
            "category",
            "card",
            "frequency",
            "frequency_display",
            "start_date",
            "end_date",
            "next_date",
            "next_date_formatted",
            "days_until_next",
            "last_processed",
            "is_active",
            "is_active_display",
            "metadata",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "user",
            "created_at",
            "updated_at",
            "last_processed",
            "is_active_display",
            "next_date_formatted",
            "days_until_next",
        ]

    def get_frequency_display(self, obj):
        return obj.get_frequency_display()

    def get_transaction_type_display(self, obj):
        return obj.get_transaction_type_display()

    def get_is_active_display(self, obj):
        return "Active" if obj.is_active else "Inactive"

    def get_next_date_formatted(self, obj):
        return obj.next_date.strftime("%Y-%m-%d %H:%M") if obj.next_date else None

    def get_days_until_next(self, obj):
        if obj.next_date:
            delta = obj.next_date - timezone.now()
            return delta.days
        return None


class RecurringTransactionCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating recurring transactions
    """

    class Meta:
        model = RecurringTransaction
        fields = [
            "name",
            "description",
            "transaction_type",
            "amount",
            "currency",
            "category",
            "card",
            "frequency",
            "start_date",
            "end_date",
            "next_date",
            "metadata",
        ]

    def validate(self, data):
        """Validate recurring transaction data"""
        request = self.context.get("request")
        user = request.user if request else None

        # Validate amount
        if data.get("amount", 0) <= 0:
            raise serializers.ValidationError(
                {"amount": "Amount must be greater than zero"}
            )

        # Validate dates
        if data.get("start_date") and data.get("end_date"):
            if data["end_date"] < data["start_date"]:
                raise serializers.ValidationError(
                    {"end_date": "End date must be after start date"}
                )

        if data.get("next_date") and data["next_date"] < timezone.now():
            raise serializers.ValidationError(
                {"next_date": "Next date must be in the future"}
            )

        # Check if category belongs to user
        if (
            data.get("category")
            and data["category"].user
            and data["category"].user != user
        ):
            raise serializers.ValidationError(
                {"category": "Category does not belong to this user"}
            )

        # Check if card belongs to user
        if data.get("card") and data["card"].user != user:
            raise serializers.ValidationError(
                {"card": "Card does not belong to this user"}
            )

        return data

    def create(self, validated_data):
        """Create recurring transaction"""
        validated_data["user"] = self.context["request"].user

        # Set next_date to start_date if not provided
        if not validated_data.get("next_date"):
            validated_data["next_date"] = validated_data.get(
                "start_date", timezone.now()
            )

        return super().create(validated_data)


class RecurringTransactionUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating recurring transactions
    """

    class Meta:
        model = RecurringTransaction
        fields = [
            "name",
            "description",
            "amount",
            "currency",
            "category",
            "card",
            "frequency",
            "end_date",
            "next_date",
            "is_active",
            "metadata",
        ]

    def validate(self, data):
        """Validate recurring transaction update"""
        if data.get("end_date") and data.get("next_date"):
            if data["end_date"] < data["next_date"]:
                raise serializers.ValidationError(
                    {"end_date": "End date must be after next date"}
                )
        return data


# ============================================================================
# BUDGET ALERT SERIALIZERS
# ============================================================================


class BudgetAlertSerializer(serializers.ModelSerializer):
    """
    Budget Alert serializer
    """

    user = UserSerializer(read_only=True)
    category = CategorySerializer(read_only=True)

    alert_type_display = serializers.SerializerMethodField()
    is_read_display = serializers.SerializerMethodField()
    is_dismissed_display = serializers.SerializerMethodField()
    time_ago = serializers.SerializerMethodField()

    class Meta:
        model = BudgetAlert
        fields = [
            "id",
            "user",
            "category",
            "alert_type",
            "alert_type_display",
            "message",
            "data",
            "is_read",
            "is_read_display",
            "is_dismissed",
            "is_dismissed_display",
            "sent_at",
            "time_ago",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "user",
            "sent_at",
            "time_ago",
            "created_at",
            "updated_at",
        ]

    def get_alert_type_display(self, obj):
        return obj.get_alert_type_display()

    def get_is_read_display(self, obj):
        return "Read" if obj.is_read else "Unread"

    def get_is_dismissed_display(self, obj):
        return "Dismissed" if obj.is_dismissed else "Active"

    def get_time_ago(self, obj):
        """Get time since alert was sent"""
        if obj.sent_at:
            delta = timezone.now() - obj.sent_at
            if delta.days > 0:
                return f"{delta.days} days ago"
            elif delta.seconds > 3600:
                return f"{delta.seconds // 3600} hours ago"
            elif delta.seconds > 60:
                return f"{delta.seconds // 60} minutes ago"
            else:
                return "Just now"
        return None


class BudgetAlertCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating budget alerts
    """

    class Meta:
        model = BudgetAlert
        fields = ["category", "alert_type", "message", "data"]

    def create(self, validated_data):
        """Create alert with user"""
        validated_data["user"] = self.context["request"].user
        validated_data["sent_at"] = timezone.now()
        return super().create(validated_data)


# ============================================================================
# TRANSACTION STATS SERIALIZERS
# ============================================================================


class TransactionStatsSerializer(serializers.Serializer):
    """
    Serializer for transaction statistics
    """

    period = serializers.DictField()
    summary = serializers.DictField()
    spending_by_category = serializers.ListField()
    income_by_category = serializers.ListField()
    monthly_trends = serializers.ListField()

    class Meta:
        fields = "__all__"


class CategorySpendingSerializer(serializers.Serializer):
    """
    Serializer for category spending breakdown
    """

    category = serializers.CharField()
    category_id = serializers.IntegerField()
    total = serializers.DecimalField(max_digits=15, decimal_places=2)
    count = serializers.IntegerField()
    percentage = serializers.DecimalField(max_digits=5, decimal_places=2)

    class Meta:
        fields = "__all__"


class MonthlyTrendSerializer(serializers.Serializer):
    """
    Serializer for monthly spending trends
    """

    month = serializers.CharField()
    income = serializers.DecimalField(max_digits=15, decimal_places=2)
    expense = serializers.DecimalField(max_digits=15, decimal_places=2)
    savings = serializers.DecimalField(max_digits=15, decimal_places=2)
    count = serializers.IntegerField()

    class Meta:
        fields = "__all__"


# ============================================================================
# EXPORT SERIALIZERS
# ============================================================================


class TransactionExportSerializer(serializers.Serializer):
    """
    Serializer for transaction export
    """

    format = serializers.ChoiceField(choices=["csv", "xlsx", "pdf"], default="csv")
    start_date = serializers.DateField(required=False)
    end_date = serializers.DateField(required=False)
    transaction_type = serializers.ChoiceField(
        choices=TransactionType.choices, required=False
    )
    status = serializers.ChoiceField(choices=TransactionStatus.choices, required=False)
    category = serializers.IntegerField(required=False)
    card = serializers.IntegerField(required=False)

    def validate(self, data):
        """Validate export data"""
        if data.get("start_date") and data.get("end_date"):
            if data["end_date"] < data["start_date"]:
                raise serializers.ValidationError(
                    {"end_date": "End date must be after start date"}
                )
        return data


# ============================================================================
# BULK SERIALIZERS
# ============================================================================


class TransactionBulkCreateSerializer(serializers.Serializer):
    """
    Serializer for bulk transaction creation
    """

    transactions = TransactionCreateSerializer(many=True)

    def create(self, validated_data):
        """Create multiple transactions at once"""
        request = self.context.get("request")
        created_transactions = []
        errors = []

        for transaction_data in validated_data.get("transactions", []):
            try:
                transaction_data["user"] = request.user
                transaction = Transaction.objects.create(**transaction_data)
                created_transactions.append(transaction)
            except Exception as e:
                errors.append({"data": transaction_data, "error": str(e)})

        return {"created": created_transactions, "errors": errors}


# ============================================================================
# ENUM SERIALIZERS (for dropdown/select options)
# ============================================================================


class TransactionTypeEnumSerializer(serializers.Serializer):
    """
    Serializer for transaction type enum
    """

    value = serializers.CharField()
    label = serializers.CharField()
    icon = serializers.CharField(required=False)


class TransactionStatusEnumSerializer(serializers.Serializer):
    """
    Serializer for transaction status enum
    """

    value = serializers.CharField()
    label = serializers.CharField()
    color = serializers.CharField(required=False)


class PaymentMethodEnumSerializer(serializers.Serializer):
    """
    Serializer for payment method enum
    """

    value = serializers.CharField()
    label = serializers.CharField()
    icon = serializers.CharField(required=False)


class RecurringFrequencyEnumSerializer(serializers.Serializer):
    """
    Serializer for recurring frequency enum
    """

    value = serializers.CharField()
    label = serializers.CharField()


# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================


def get_transaction_type_choices():
    """Get transaction type choices for dropdown"""
    icons = {
        "income": "💰",
        "expense": "💸",
        "transfer": "🔄",
        "savings": "🏦",
        "investment": "📈",
    }
    return [
        {"value": choice[0], "label": choice[1], "icon": icons.get(choice[0], "💳")}
        for choice in TransactionType.choices
    ]


def get_transaction_status_choices():
    """Get transaction status choices for dropdown with colors"""
    colors = {
        "pending": "#F59E0B",
        "processing": "#3B82F6",
        "completed": "#10B981",
        "failed": "#EF4444",
        "cancelled": "#6B7280",
        "refunded": "#8B5CF6",
        "declined": "#DC2626",
        "scheduled": "#06B6D4",
    }
    return [
        {
            "value": choice[0],
            "label": choice[1],
            "color": colors.get(choice[0], "#6B7280"),
        }
        for choice in TransactionStatus.choices
    ]


def get_payment_method_choices():
    """Get payment method choices for dropdown with icons"""
    icons = {
        "card": "💳",
        "bank_transfer": "🏦",
        "cash": "💵",
        "cheque": "📝",
        "digital_wallet": "📱",
        "crypto": "₿",
        "other": "📌",
    }
    return [
        {"value": choice[0], "label": choice[1], "icon": icons.get(choice[0], "💳")}
        for choice in PaymentMethod.choices
    ]


def get_recurring_frequency_choices():
    """Get recurring frequency choices for dropdown"""
    return [
        {"value": choice[0], "label": choice[1]}
        for choice in RecurringFrequency.choices
    ]


# ============================================================================
# VALIDATION MIXINS
# ============================================================================


class TransactionValidationMixin:
    """
    Mixin for transaction validation methods
    """

    def validate_amount(self, value):
        """Validate amount"""
        if value is None or value <= 0:
            raise serializers.ValidationError("Amount must be greater than zero")
        if value > 999999999.99:
            raise serializers.ValidationError("Amount is too large")
        return value

    def validate_transaction_date(self, value):
        """Validate transaction date"""
        if value and value > timezone.now():
            raise serializers.ValidationError(
                "Transaction date cannot be in the future"
            )
        return value

    def validate_currency(self, value):
        """Validate currency"""
        valid_currencies = [
            "USD",
            "EUR",
            "GBP",
            "JPY",
            "CAD",
            "AUD",
            "CHF",
            "CNY",
            "INR",
            "BRL",
            "MXN",
            "KRW",
        ]
        if value and value not in valid_currencies:
            raise serializers.ValidationError(
                f"Currency must be one of: {', '.join(valid_currencies)}"
            )
        return value

    def validate_tags(self, value):
        """Validate tags"""
        if value and len(value) > 20:
            raise serializers.ValidationError("Maximum 20 tags allowed")
        for tag in value:
            if len(tag) > 50:
                raise serializers.ValidationError(f"Tag '{tag}' exceeds 50 characters")
        return value


class RecurringValidationMixin:
    """
    Mixin for recurring transaction validation
    """

    def validate_frequency(self, value):
        """Validate frequency"""
        if value not in dict(RecurringFrequency.choices):
            raise serializers.ValidationError(f"Invalid frequency: {value}")
        return value

    def validate_next_date(self, value):
        """Validate next date"""
        if value and value < timezone.now():
            raise serializers.ValidationError("Next date must be in the future")
        return value
