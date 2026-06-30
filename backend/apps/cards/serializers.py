# apps/cards/serializers.py
import re
from decimal import Decimal

from apps.accounts.serializers import UserSerializer
from django.utils import timezone
from rest_framework import serializers

from .models import (
    Card,
    CardBrand,
    CardFee,
    CardRequest,
    CardStatus,
    CardTransaction,
    CardType,
    RequestStatus,
    TransactionStatus,
    TransactionType,
)

# ============================================================================
# CARD SERIALIZERS
# ============================================================================


class CardSerializer(serializers.ModelSerializer):
    """
    Main Card serializer with all fields and computed properties
    """

    user = UserSerializer(read_only=True)
    masked_number = serializers.SerializerMethodField()
    is_expired = serializers.SerializerMethodField()
    is_locked = serializers.SerializerMethodField()
    card_brand_display = serializers.SerializerMethodField()
    card_type_display = serializers.SerializerMethodField()
    status_display = serializers.SerializerMethodField()
    available_credit = serializers.SerializerMethodField()
    utilization_ratio = serializers.SerializerMethodField()
    card_holder_initial = serializers.SerializerMethodField()
    transaction_count = serializers.SerializerMethodField()
    total_spent = serializers.SerializerMethodField()

    class Meta:
        model = Card
        fields = [
            "id",
            "user",
            "card_number",
            "masked_number",
            "card_brand",
            "card_brand_display",
            "card_type",
            "card_type_display",
            "status",
            "status_display",
            "card_holder_name",
            "card_holder_initial",
            "expiry_date",
            "cvv",
            "credit_limit",
            "available_balance",
            "available_credit",
            "utilization_ratio",
            "currency",
            "daily_limit",
            "daily_spent",
            "last_spent_reset",
            "is_contactless",
            "is_international",
            "is_virtual",
            "physical_card_issued",
            "physical_card_shipped_at",
            "physical_card_delivered_at",
            "tracking_number",
            "last_used_at",
            "last_used_ip",
            "failed_attempts",
            "locked_until",
            "is_expired",
            "is_locked",
            "notification_email",
            "notification_sms",
            "notification_push",
            "transaction_count",
            "total_spent",
            "metadata",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "user",
            "card_number",
            "masked_number",
            "available_balance",
            "available_credit",
            "utilization_ratio",
            "daily_spent",
            "last_spent_reset",
            "last_used_at",
            "last_used_ip",
            "failed_attempts",
            "locked_until",
            "is_expired",
            "is_locked",
            "transaction_count",
            "total_spent",
            "created_at",
            "updated_at",
        ]

    def get_masked_number(self, obj):
        """Return masked card number"""
        return obj.mask_card_number()

    def get_is_expired(self, obj):
        """Check if card is expired"""
        return obj.is_expired()

    def get_is_locked(self, obj):
        """Check if card is locked"""
        return obj.is_locked()

    def get_card_brand_display(self, obj):
        """Get card brand display name"""
        return obj.get_card_brand_display()

    def get_card_type_display(self, obj):
        """Get card type display name"""
        return obj.get_card_type_display()

    def get_status_display(self, obj):
        """Get status display name"""
        return obj.get_status_display()

    def get_available_credit(self, obj):
        """Get available credit"""
        return obj.get_available_credit()

    def get_utilization_ratio(self, obj):
        """Get credit utilization ratio"""
        return obj.get_utilization_ratio()

    def get_card_holder_initial(self, obj):
        """Get card holder initials"""
        if obj.card_holder_name:
            parts = obj.card_holder_name.split()
            if len(parts) >= 2:
                return f"{parts[0][0]}{parts[-1][0]}".upper()
            return parts[0][:2].upper() if parts else ""
        return ""

    def get_transaction_count(self, obj):
        """Get count of transactions for this card from cards app"""
        return obj.card_transactions.count()

    def get_total_spent(self, obj):
        """Get total spent on this card from cards app"""
        from django.db.models import Sum

        result = obj.card_transactions.filter(
            transaction_type__in=["purchase", "withdrawal"], status="completed"
        ).aggregate(total=Sum("amount"))
        return result["total"] or Decimal("0.00")


class CardListSerializer(serializers.ModelSerializer):
    """
    Lightweight Card serializer for list views
    """

    masked_number = serializers.SerializerMethodField()
    status_display = serializers.SerializerMethodField()
    card_type_display = serializers.SerializerMethodField()
    card_brand_display = serializers.SerializerMethodField()

    class Meta:
        model = Card
        fields = [
            "id",
            "masked_number",
            "card_type",
            "card_type_display",
            "card_brand",
            "card_brand_display",
            "status",
            "status_display",
            "available_balance",
            "currency",
            "is_expired",
            "is_locked",
        ]

    def get_masked_number(self, obj):
        return obj.mask_card_number()

    def get_status_display(self, obj):
        return obj.get_status_display()

    def get_card_type_display(self, obj):
        return obj.get_card_type_display()

    def get_card_brand_display(self, obj):
        return obj.get_card_brand_display()


class CardCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating a new card
    """

    class Meta:
        model = Card
        fields = [
            "card_type",
            "card_holder_name",
            "expiry_date",
            "credit_limit",
            "currency",
            "daily_limit",
            "is_contactless",
            "is_international",
            "is_virtual",
            "notification_email",
            "notification_sms",
            "notification_push",
        ]

    def validate_expiry_date(self, value):
        """Ensure expiry date is in the future"""
        if value <= timezone.now().date():
            raise serializers.ValidationError("Expiry date must be in the future")
        return value

    def validate_card_holder_name(self, value):
        """Validate card holder name"""
        if not value or len(value.strip()) < 2:
            raise serializers.ValidationError(
                "Card holder name must be at least 2 characters"
            )
        # Check for valid characters (letters, spaces, dots, hyphens)
        if not re.match(r"^[A-Za-z\s\.\-]+$", value):
            raise serializers.ValidationError(
                "Card holder name can only contain letters, spaces, dots, and hyphens"
            )
        return value.strip()

    def create(self, validated_data):
        """Create card with auto-generated card number and CVV"""
        import random

        # Generate card number (16 digits)
        card_number = "".join(str(random.randint(0, 9)) for _ in range(16))

        # Generate CVV (3 digits)
        cvv = "".join(str(random.randint(0, 9)) for _ in range(3))

        validated_data["card_number"] = card_number
        validated_data["cvv"] = cvv
        validated_data["user"] = self.context["request"].user
        validated_data["available_balance"] = validated_data.get("credit_limit", 0)

        return super().create(validated_data)


class CardUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating a card
    """

    class Meta:
        model = Card
        fields = [
            "card_holder_name",
            "status",
            "daily_limit",
            "is_contactless",
            "is_international",
            "notification_email",
            "notification_sms",
            "notification_push",
            "metadata",
        ]

    def validate_card_holder_name(self, value):
        """Validate card holder name"""
        if value and len(value.strip()) < 2:
            raise serializers.ValidationError(
                "Card holder name must be at least 2 characters"
            )
        if value and not re.match(r"^[A-Za-z\s\.\-]+$", value):
            raise serializers.ValidationError(
                "Card holder name can only contain letters, spaces, dots, and hyphens"
            )
        return value.strip() if value else value

    def validate_status(self, value):
        """Validate status transitions"""
        if self.instance:
            valid_transitions = {
                CardStatus.PENDING: [
                    CardStatus.ACTIVE,
                    CardStatus.INACTIVE,
                    CardStatus.BLOCKED,
                ],
                CardStatus.ACTIVE: [
                    CardStatus.INACTIVE,
                    CardStatus.BLOCKED,
                    CardStatus.EXPIRED,
                    CardStatus.LOST,
                    CardStatus.STOLEN,
                    CardStatus.CLOSED,
                ],
                CardStatus.INACTIVE: [
                    CardStatus.ACTIVE,
                    CardStatus.BLOCKED,
                    CardStatus.CLOSED,
                ],
                CardStatus.BLOCKED: [
                    CardStatus.ACTIVE,
                    CardStatus.INACTIVE,
                    CardStatus.CLOSED,
                ],
                CardStatus.EXPIRED: [CardStatus.CLOSED],
                CardStatus.LOST: [CardStatus.CLOSED],
                CardStatus.STOLEN: [CardStatus.CLOSED],
                CardStatus.CLOSED: [],
            }
            current_status = self.instance.status
            if value not in valid_transitions.get(current_status, []):
                raise serializers.ValidationError(
                    f"Cannot transition from {self.instance.get_status_display()} to {dict(CardStatus.choices).get(value)}"
                )
        return value


class CardActionSerializer(serializers.Serializer):
    """
    Serializer for card actions (lock, unlock, etc.)
    """

    action = serializers.ChoiceField(
        choices=[
            "lock",
            "unlock",
            "activate",
            "deactivate",
            "report_lost",
            "report_stolen",
        ]
    )
    duration_minutes = serializers.IntegerField(
        required=False,
        min_value=1,
        max_value=1440,
        default=30,
        help_text="Lock duration in minutes (only for lock action)",
    )
    reason = serializers.CharField(
        required=False, allow_blank=True, help_text="Reason for the action"
    )

    def validate(self, data):
        """Validate action data"""
        action = data.get("action")
        if action == "lock" and not data.get("duration_minutes"):
            data["duration_minutes"] = 30
        return data


# ============================================================================
# TRANSACTION SERIALIZERS (Cards App)
# ============================================================================


class CardTransactionSerializer(serializers.ModelSerializer):
    """
    Card Transaction serializer for cards app
    """

    card_masked = serializers.SerializerMethodField()
    user_email = serializers.SerializerMethodField()
    total_amount = serializers.SerializerMethodField()
    transaction_type_display = serializers.SerializerMethodField()
    status_display = serializers.SerializerMethodField()
    source_display = serializers.SerializerMethodField()

    class Meta:
        model = CardTransaction
        fields = [
            "id",
            "card",
            "card_masked",
            "user",
            "user_email",
            "transaction_id",
            "transaction_type",
            "transaction_type_display",
            "amount",
            "currency",
            "status",
            "status_display",
            "source",
            "source_display",
            "merchant_name",
            "merchant_category",
            "merchant_id",
            "location",
            "latitude",
            "longitude",
            "country_code",
            "reference_number",
            "authorization_code",
            "transaction_date",
            "completed_date",
            "processing_fee",
            "currency_conversion_fee",
            "exchange_rate",
            "total_amount",
            "metadata",
            "fraud_score",
            "is_fraud_review",
            "fraud_review_notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "user",
            "transaction_id",
            "card_masked",
            "user_email",
            "total_amount",
            "created_at",
            "updated_at",
        ]

    def get_card_masked(self, obj):
        return obj.card.mask_card_number() if obj.card else None

    def get_user_email(self, obj):
        return obj.user.email if obj.user else None

    def get_total_amount(self, obj):
        return obj.get_total_amount()

    def get_transaction_type_display(self, obj):
        return obj.get_transaction_type_display()

    def get_status_display(self, obj):
        return obj.get_status_display()

    def get_source_display(self, obj):
        return obj.get_source_display()


class CardTransactionCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating a card transaction
    """

    class Meta:
        model = CardTransaction
        fields = [
            "card",
            "transaction_type",
            "amount",
            "currency",
            "source",
            "merchant_name",
            "merchant_category",
            "merchant_id",
            "location",
            "latitude",
            "longitude",
            "country_code",
            "reference_number",
            "metadata",
        ]

    def validate(self, data):
        """Validate transaction"""
        card = data.get("card")
        amount = data.get("amount")
        user = self.context["request"].user

        # Check if card belongs to user
        if card.user != user:
            raise serializers.ValidationError(
                {"card": "This card does not belong to the authenticated user"}
            )

        # Check if card is active
        if card.status != CardStatus.ACTIVE:
            raise serializers.ValidationError(
                f"Card is not active. Current status: {card.get_status_display()}"
            )

        # Check if card is expired
        if card.is_expired():
            raise serializers.ValidationError("Card has expired")

        # Check if card is locked
        if card.is_locked():
            raise serializers.ValidationError("Card is locked")

        # Check sufficient balance
        if not card.has_sufficient_balance(amount):
            raise serializers.ValidationError("Insufficient balance")

        # Check daily limit
        if not card.has_sufficient_daily_limit(amount):
            raise serializers.ValidationError("Daily limit exceeded")

        return data

    def create(self, validated_data):
        """Create transaction"""
        validated_data["user"] = self.context["request"].user
        return super().create(validated_data)


class CardTransactionUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating a card transaction
    """

    class Meta:
        model = CardTransaction
        fields = [
            "status",
            "merchant_name",
            "merchant_category",
            "merchant_id",
            "location",
            "latitude",
            "longitude",
            "country_code",
            "reference_number",
            "authorization_code",
            "fraud_score",
            "is_fraud_review",
            "fraud_review_notes",
            "metadata",
        ]

    def validate_status(self, value):
        """Validate status transition"""
        if self.instance:
            # Prevent changing from completed to pending
            if (
                self.instance.status == TransactionStatus.COMPLETED
                and value != TransactionStatus.REFUNDED
            ):
                raise serializers.ValidationError(
                    "Cannot change status from completed to anything other than refunded"
                )
        return value


# ============================================================================
# CARD REQUEST SERIALIZERS
# ============================================================================


class CardRequestSerializer(serializers.ModelSerializer):
    """
    Card Request serializer
    """

    user = UserSerializer(read_only=True)
    approved_by_email = serializers.SerializerMethodField()
    request_type_display = serializers.SerializerMethodField()
    card_type_display = serializers.SerializerMethodField()
    status_display = serializers.SerializerMethodField()

    class Meta:
        model = CardRequest
        fields = [
            "id",
            "user",
            "request_type",
            "request_type_display",
            "card_type",
            "card_type_display",
            "status",
            "status_display",
            "full_name",
            "shipping_address",
            "phone_number",
            "preferred_design",
            "notes",
            "id_document",
            "proof_of_address",
            "approved_by",
            "approved_by_email",
            "approved_date",
            "rejection_reason",
            "rejected_date",
            "tracking_number",
            "shipped_date",
            "delivered_date",
            "expected_delivery_date",
            "metadata",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "user",
            "status",
            "approved_by",
            "approved_date",
            "rejection_reason",
            "rejected_date",
            "tracking_number",
            "shipped_date",
            "delivered_date",
            "created_at",
            "updated_at",
        ]

    def get_approved_by_email(self, obj):
        return obj.approved_by.email if obj.approved_by else None

    def get_request_type_display(self, obj):
        return obj.get_request_type_display()

    def get_card_type_display(self, obj):
        return obj.get_card_type_display()

    def get_status_display(self, obj):
        return obj.get_status_display()


class CardRequestCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating a card request
    """

    class Meta:
        model = CardRequest
        fields = [
            "request_type",
            "card_type",
            "full_name",
            "shipping_address",
            "phone_number",
            "preferred_design",
            "notes",
            "id_document",
            "proof_of_address",
        ]

    def validate_phone_number(self, value):
        """Validate phone number"""
        if not value:
            raise serializers.ValidationError("Phone number is required")
        # Remove any non-digit characters
        cleaned = re.sub(r"[\s\-\(\)\.]", "", value)
        if not re.match(r"^\+?\d{7,15}$", cleaned):
            raise serializers.ValidationError(
                "Phone number must be in international format (e.g., +1234567890)"
            )
        return value

    def validate(self, data):
        """Validate request data"""
        user = self.context["request"].user

        # Check for duplicate pending requests
        if CardRequest.objects.filter(
            user=user, status__in=[RequestStatus.PENDING, RequestStatus.PROCESSING]
        ).exists():
            raise serializers.ValidationError("You already have a pending card request")

        return data

    def create(self, validated_data):
        """Create card request"""
        validated_data["user"] = self.context["request"].user
        return super().create(validated_data)


class CardRequestAdminUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for admin updates to card requests
    """

    class Meta:
        model = CardRequest
        fields = [
            "status",
            "approved_by",
            "approved_date",
            "rejection_reason",
            "rejected_date",
            "tracking_number",
            "shipped_date",
            "delivered_date",
            "expected_delivery_date",
            "metadata",
        ]
        read_only_fields = ["approved_by", "approved_date", "rejected_date"]

    def validate_status(self, value):
        """Validate status transitions"""
        if self.instance:
            valid_transitions = {
                RequestStatus.PENDING: [
                    RequestStatus.APPROVED,
                    RequestStatus.REJECTED,
                    RequestStatus.CANCELLED,
                ],
                RequestStatus.PROCESSING: [
                    RequestStatus.APPROVED,
                    RequestStatus.REJECTED,
                    RequestStatus.CANCELLED,
                ],
                RequestStatus.APPROVED: [
                    RequestStatus.PROCESSING,
                    RequestStatus.REJECTED,
                    RequestStatus.CANCELLED,
                ],
                RequestStatus.REJECTED: [],
                RequestStatus.CANCELLED: [],
                RequestStatus.SHIPPED: [
                    RequestStatus.DELIVERED,
                    RequestStatus.CANCELLED,
                ],
                RequestStatus.DELIVERED: [],
            }
            current_status = self.instance.status
            if value not in valid_transitions.get(current_status, []):
                raise serializers.ValidationError(
                    f"Cannot transition from {self.instance.get_status_display()} to {dict(RequestStatus.choices).get(value)}"
                )
        return value


# ============================================================================
# CARD FEE SERIALIZERS
# ============================================================================


class CardFeeSerializer(serializers.ModelSerializer):
    """
    Card Fee serializer
    """

    fee_type_display = serializers.SerializerMethodField()
    is_active_display = serializers.SerializerMethodField()

    class Meta:
        model = CardFee
        fields = [
            "id",
            "card",
            "fee_type",
            "fee_type_display",
            "amount",
            "currency",
            "is_percentage",
            "percentage_rate",
            "applies_from",
            "applies_until",
            "description",
            "is_active",
            "is_active_display",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def get_fee_type_display(self, obj):
        return obj.get_fee_type_display()

    def get_is_active_display(self, obj):
        return "Active" if obj.is_active else "Inactive"


class CardFeeCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating a card fee
    """

    class Meta:
        model = CardFee
        fields = [
            "fee_type",
            "amount",
            "currency",
            "is_percentage",
            "percentage_rate",
            "applies_from",
            "applies_until",
            "description",
            "is_active",
        ]

    def validate(self, data):
        """Validate fee data"""
        if data.get("is_percentage") and not data.get("percentage_rate"):
            raise serializers.ValidationError(
                {
                    "percentage_rate": "Percentage rate is required for percentage-based fees"
                }
            )

        if data.get("is_percentage") and data.get("percentage_rate"):
            if data["percentage_rate"] < 0 or data["percentage_rate"] > 100:
                raise serializers.ValidationError(
                    {"percentage_rate": "Percentage rate must be between 0 and 100"}
                )

        # Validate dates
        if data.get("applies_from") and data.get("applies_until"):
            if data["applies_until"] < data["applies_from"]:
                raise serializers.ValidationError(
                    {"applies_until": "End date must be after start date"}
                )

        return data


# ============================================================================
# CARD STATS SERIALIZERS
# ============================================================================


class CardStatsSerializer(serializers.Serializer):
    """
    Serializer for card statistics
    """

    total_cards = serializers.IntegerField()
    active_cards = serializers.IntegerField()
    cards = CardSerializer(many=True)
    spending = serializers.DictField()
    transactions_count_30d = serializers.IntegerField()

    class Meta:
        fields = "__all__"


class CardTransactionStatsSerializer(serializers.Serializer):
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


# ============================================================================
# BULK SERIALIZERS
# ============================================================================


class CardBulkCreateSerializer(serializers.Serializer):
    """
    Serializer for bulk card creation
    """

    cards = CardCreateSerializer(many=True)

    def create(self, validated_data):
        """Create multiple cards at once"""
        request = self.context.get("request")
        created_cards = []
        errors = []

        for card_data in validated_data.get("cards", []):
            try:
                card_data["user"] = request.user
                card = Card.objects.create(**card_data)
                created_cards.append(card)
            except Exception as e:
                errors.append({"data": card_data, "error": str(e)})

        return {"created": created_cards, "errors": errors}


class CardExportSerializer(serializers.Serializer):
    """
    Serializer for card export data
    """

    format = serializers.ChoiceField(choices=["csv", "xlsx", "pdf"], default="csv")
    start_date = serializers.DateField(required=False)
    end_date = serializers.DateField(required=False)
    card_type = serializers.ChoiceField(choices=CardType.choices, required=False)
    status = serializers.ChoiceField(choices=CardStatus.choices, required=False)

    def validate(self, data):
        """Validate export data"""
        if data.get("start_date") and data.get("end_date"):
            if data["end_date"] < data["start_date"]:
                raise serializers.ValidationError(
                    {"end_date": "End date must be after start date"}
                )
        return data


# ============================================================================
# ENUM SERIALIZERS (for dropdown/select options)
# ============================================================================


class CardTypeEnumSerializer(serializers.Serializer):
    """
    Serializer for card type enum
    """

    value = serializers.CharField()
    label = serializers.CharField()


class CardStatusEnumSerializer(serializers.Serializer):
    """
    Serializer for card status enum
    """

    value = serializers.CharField()
    label = serializers.CharField()


class CardBrandEnumSerializer(serializers.Serializer):
    """
    Serializer for card brand enum
    """

    value = serializers.CharField()
    label = serializers.CharField()


class TransactionTypeEnumSerializer(serializers.Serializer):
    """
    Serializer for transaction type enum
    """

    value = serializers.CharField()
    label = serializers.CharField()


class RequestStatusEnumSerializer(serializers.Serializer):
    """
    Serializer for request status enum
    """

    value = serializers.CharField()
    label = serializers.CharField()


# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================


def get_card_type_choices():
    """Get card type choices for dropdown"""
    return [{"value": choice[0], "label": choice[1]} for choice in CardType.choices]


def get_card_status_choices():
    """Get card status choices for dropdown"""
    return [{"value": choice[0], "label": choice[1]} for choice in CardStatus.choices]


def get_card_brand_choices():
    """Get card brand choices for dropdown"""
    return [{"value": choice[0], "label": choice[1]} for choice in CardBrand.choices]


def get_transaction_type_choices():
    """Get transaction type choices for dropdown"""
    return [
        {"value": choice[0], "label": choice[1]} for choice in TransactionType.choices
    ]


def get_request_status_choices():
    """Get request status choices for dropdown"""
    return [
        {"value": choice[0], "label": choice[1]} for choice in RequestStatus.choices
    ]


# ============================================================================
# MIXIN CLASSES
# ============================================================================


class CardValidationMixin:
    """
    Mixin for card validation methods
    """

    def validate_card_number(self, value):
        """Validate card number using Luhn algorithm"""
        if not value:
            return value

        # Remove spaces and dashes
        cleaned = re.sub(r"[\s\-]", "", str(value))

        # Check length
        if len(cleaned) != 16:
            raise serializers.ValidationError("Card number must be exactly 16 digits")

        # Check if all digits
        if not cleaned.isdigit():
            raise serializers.ValidationError("Card number must contain only digits")

        # Luhn algorithm check
        def luhn_check(card_num):
            total = 0
            reverse_digits = card_num[::-1]
            for i, digit in enumerate(reverse_digits):
                n = int(digit)
                if i % 2 == 1:
                    n *= 2
                    if n > 9:
                        n -= 9
                total += n
            return total % 10 == 0

        if not luhn_check(cleaned):
            raise serializers.ValidationError("Invalid card number")

        return cleaned

    def validate_expiry_date(self, value):
        """Validate expiry date"""
        if value and value < timezone.now().date():
            raise serializers.ValidationError("Expiry date must be in the future")
        return value

    def validate_cvv(self, value):
        """Validate CVV"""
        if value and not re.match(r"^\d{3,4}$", str(value)):
            raise serializers.ValidationError("CVV must be 3 or 4 digits")
        return value


class CardTransactionValidationMixin:
    """
    Mixin for transaction validation methods
    """

    def validate_amount(self, value):
        """Validate amount"""
        if value and value <= 0:
            raise serializers.ValidationError("Amount must be greater than zero")
        return value

    def validate_transaction_type(self, value):
        """Validate transaction type"""
        if value not in dict(TransactionType.choices):
            raise serializers.ValidationError(f"Invalid transaction type: {value}")
        return value
