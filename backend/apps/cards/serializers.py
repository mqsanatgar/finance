from apps.accounts.serializers import UserSerializer
from django.utils import timezone
from rest_framework import serializers

from .models import Card, CardFee, CardRequest, CardStatus, CardTransaction


class CardSerializer(serializers.ModelSerializer):
    """Main Card serializer"""

    user = UserSerializer(read_only=True)
    masked_number = serializers.SerializerMethodField()
    is_expired = serializers.SerializerMethodField()
    is_locked = serializers.SerializerMethodField()
    card_brand_display = serializers.SerializerMethodField()
    card_type_display = serializers.SerializerMethodField()
    status_display = serializers.SerializerMethodField()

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
            "expiry_date",
            "cvv",
            "credit_limit",
            "available_balance",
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
            "daily_spent",
            "last_spent_reset",
            "last_used_at",
            "last_used_ip",
            "failed_attempts",
            "locked_until",
            "created_at",
            "updated_at",
        ]

    def get_masked_number(self, obj):
        return obj.mask_card_number()

    def get_is_expired(self, obj):
        return obj.is_expired()

    def get_is_locked(self, obj):
        return obj.is_locked()

    def get_card_brand_display(self, obj):
        return obj.get_card_brand_display()

    def get_card_type_display(self, obj):
        return obj.get_card_type_display()

    def get_status_display(self, obj):
        return obj.get_status_display()


class CardCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating a new card"""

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
        ]

    def validate_expiry_date(self, value):
        """Ensure expiry date is in the future"""
        if value <= timezone.now().date():
            raise serializers.ValidationError("Expiry date must be in the future")
        return value

    def create(self, validated_data):
        """Create card with auto-generated card number and CVV"""
        import random

        # Generate card number and CVV
        validated_data["card_number"] = "".join(
            str(random.randint(0, 9)) for _ in range(16)
        )
        validated_data["cvv"] = "".join(str(random.randint(0, 9)) for _ in range(3))
        validated_data["user"] = self.context["request"].user
        validated_data["available_balance"] = validated_data.get("credit_limit", 0)

        return super().create(validated_data)


class CardTransactionSerializer(serializers.ModelSerializer):
    """Card Transaction serializer"""

    card_masked = serializers.SerializerMethodField()
    user_email = serializers.SerializerMethodField()
    total_amount = serializers.SerializerMethodField()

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
            "amount",
            "currency",
            "status",
            "source",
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


class CardTransactionCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating a transaction"""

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

        # Check if card is active
        if card.status != CardStatus.ACTIVE:
            raise serializers.ValidationError(
                "Card is not active. Current status: {}".format(
                    card.get_status_display()
                )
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


class CardRequestSerializer(serializers.ModelSerializer):
    """Card Request serializer"""

    user = UserSerializer(read_only=True)
    approved_by_email = serializers.SerializerMethodField()

    class Meta:
        model = CardRequest
        fields = [
            "id",
            "user",
            "request_type",
            "card_type",
            "status",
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


class CardRequestCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating a card request"""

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

    def create(self, validated_data):
        validated_data["user"] = self.context["request"].user
        return super().create(validated_data)


class CardFeeSerializer(serializers.ModelSerializer):
    """Card Fee serializer"""

    class Meta:
        model = CardFee
        fields = "__all__"
        read_only_fields = ["id", "created_at", "updated_at"]
