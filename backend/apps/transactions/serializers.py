# apps/transactions/serializers.py
from decimal import Decimal

from apps.accounts.serializers import UserSerializer
from apps.cards.serializers import CardSerializer
from apps.categories.serializers import CategorySerializer
from django.db.models import Sum
from rest_framework import serializers

from .models import (
    BudgetAlert,
    RecurringTransaction,
    Transaction,
    TransactionAttachment,
    TransactionNote,
    TransactionSplit,
)


class TransactionSerializer(serializers.ModelSerializer):
    """Main Transaction serializer"""

    user = UserSerializer(read_only=True)
    card = CardSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    total_amount = serializers.SerializerMethodField()
    is_completed = serializers.SerializerMethodField()
    is_pending = serializers.SerializerMethodField()
    transaction_type_display = serializers.SerializerMethodField()
    status_display = serializers.SerializerMethodField()
    payment_method_display = serializers.SerializerMethodField()
    recurring_frequency_display = serializers.SerializerMethodField()

    class Meta:
        model = Transaction
        fields = [
            "id",
            "transaction_id",
            "user",
            "card",
            "category",
            "transaction_type",
            "transaction_type_display",
            "amount",
            "currency",
            "status",
            "status_display",
            "description",
            "notes",
            "merchant_name",
            "merchant_category",
            "merchant_id",
            "payment_method",
            "payment_method_display",
            "reference_number",
            "authorization_code",
            "location",
            "latitude",
            "longitude",
            "country_code",
            "transaction_date",
            "completed_date",
            "is_recurring",
            "recurring_frequency",
            "recurring_frequency_display",
            "recurring_end_date",
            "recurring_next_date",
            "parent_transaction",
            "tags",
            "attachments",
            "metadata",
            "total_amount",
            "is_completed",
            "is_pending",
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
            "created_at",
            "updated_at",
        ]

    def get_total_amount(self, obj):
        return obj.get_total_amount()

    def get_is_completed(self, obj):
        return obj.is_completed()

    def get_is_pending(self, obj):
        return obj.is_pending()

    def get_transaction_type_display(self, obj):
        return obj.get_transaction_type_display()

    def get_status_display(self, obj):
        return obj.get_status_display()

    def get_payment_method_display(self, obj):
        return obj.get_payment_method_display()

    def get_recurring_frequency_display(self, obj):
        return (
            obj.get_recurring_frequency_display() if obj.recurring_frequency else None
        )


class TransactionCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating transactions"""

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

        # Check if card belongs to user
        if data.get("card"):
            card = data["card"]
            if card.user != request.user:
                raise serializers.ValidationError(
                    {"card": "Card does not belong to this user"}
                )

        # Check if category belongs to user or is system
        if data.get("category"):
            category = data["category"]
            if category.user and category.user != request.user:
                raise serializers.ValidationError(
                    {"category": "Category does not belong to this user"}
                )

        # Validate recurring transaction
        if data.get("is_recurring"):
            if not data.get("recurring_frequency"):
                raise serializers.ValidationError(
                    {
                        "recurring_frequency": "Recurring frequency is required for recurring transactions"
                    }
                )

        return data

    def create(self, validated_data):
        """Create transaction with user"""
        validated_data["user"] = self.context["request"].user
        return super().create(validated_data)


class TransactionUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating transactions"""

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


class TransactionAttachmentSerializer(serializers.ModelSerializer):
    """Transaction Attachment serializer"""

    class Meta:
        model = TransactionAttachment
        fields = "__all__"
        read_only_fields = ["id", "created_at", "updated_at"]


class TransactionNoteSerializer(serializers.ModelSerializer):
    """Transaction Note serializer"""

    user = UserSerializer(read_only=True)

    class Meta:
        model = TransactionNote
        fields = "__all__"
        read_only_fields = ["id", "user", "created_at", "updated_at"]


class TransactionNoteCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating notes"""

    class Meta:
        model = TransactionNote
        fields = ["content", "is_private", "metadata"]

    def create(self, validated_data):
        validated_data["user"] = self.context["request"].user
        validated_data["transaction"] = self.context["transaction"]
        return super().create(validated_data)


class TransactionSplitSerializer(serializers.ModelSerializer):
    """Transaction Split serializer"""

    category = CategorySerializer(read_only=True)

    class Meta:
        model = TransactionSplit
        fields = "__all__"
        read_only_fields = ["id", "created_at", "updated_at"]


class TransactionSplitCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating splits"""

    class Meta:
        model = TransactionSplit
        fields = ["category", "amount", "percentage", "description", "metadata"]

    def validate(self, data):
        """Validate split data"""
        # Get transaction from context
        transaction = self.context.get("transaction")
        if transaction:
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

        return data


class RecurringTransactionSerializer(serializers.ModelSerializer):
    """Recurring Transaction serializer"""

    user = UserSerializer(read_only=True)
    card = CardSerializer(read_only=True)
    category = CategorySerializer(read_only=True)

    class Meta:
        model = RecurringTransaction
        fields = "__all__"
        read_only_fields = ["id", "user", "created_at", "updated_at"]


class RecurringTransactionCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating recurring transactions"""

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

    def create(self, validated_data):
        validated_data["user"] = self.context["request"].user
        return super().create(validated_data)


class BudgetAlertSerializer(serializers.ModelSerializer):
    """Budget Alert serializer"""

    user = UserSerializer(read_only=True)
    category = CategorySerializer(read_only=True)

    class Meta:
        model = BudgetAlert
        fields = "__all__"
        read_only_fields = ["id", "user", "sent_at", "created_at", "updated_at"]
