from django.contrib import admin

from .models import Card, CardFee, CardRequest, CardTransaction


@admin.register(Card)
class CardAdmin(admin.ModelAdmin):
    list_display = (
        "masked_card",
        "user",
        "card_type",
        "card_brand",
        "status",
        "available_balance",
        "is_expired_display",
    )
    list_filter = ("card_type", "card_brand", "status", "is_virtual")
    search_fields = ("card_number", "user__email", "user__username", "card_holder_name")
    readonly_fields = ("card_number", "cvv", "created_at", "updated_at")

    fieldsets = (
        (
            "Card Information",
            {
                "fields": (
                    "user",
                    "card_number",
                    "card_brand",
                    "card_type",
                    "card_holder_name",
                    "expiry_date",
                    "cvv",
                    "status",
                )
            },
        ),
        (
            "Financial",
            {
                "fields": (
                    "credit_limit",
                    "available_balance",
                    "currency",
                    "daily_limit",
                    "daily_spent",
                )
            },
        ),
        ("Features", {"fields": ("is_contactless", "is_international", "is_virtual")}),
        (
            "Physical Card",
            {
                "fields": (
                    "physical_card_issued",
                    "physical_card_shipped_at",
                    "physical_card_delivered_at",
                    "tracking_number",
                )
            },
        ),
        (
            "Security",
            {
                "fields": (
                    "last_used_at",
                    "last_used_ip",
                    "failed_attempts",
                    "locked_until",
                )
            },
        ),
        (
            "Notifications",
            {"fields": ("notification_email", "notification_sms", "notification_push")},
        ),
        (
            "Timestamps",
            {"fields": ("created_at", "updated_at"), "classes": ("collapse",)},
        ),
    )

    def masked_card(self, obj):
        return obj.mask_card_number()

    masked_card.short_description = "Card Number"

    def is_expired_display(self, obj):
        return obj.is_expired()

    is_expired_display.boolean = True
    is_expired_display.short_description = "Expired"

    actions = ["activate_cards", "deactivate_cards", "lock_cards", "unlock_cards"]

    def activate_cards(self, request, queryset):
        updated = queryset.update(status="active")
        self.message_user(request, f"{updated} cards activated.")

    activate_cards.short_description = "Activate selected cards"

    def deactivate_cards(self, request, queryset):
        updated = queryset.update(status="inactive")
        self.message_user(request, f"{updated} cards deactivated.")

    deactivate_cards.short_description = "Deactivate selected cards"

    def lock_cards(self, request, queryset):
        for card in queryset:
            card.lock_card()
        self.message_user(request, f"{queryset.count()} cards locked.")

    lock_cards.short_description = "Lock selected cards"

    def unlock_cards(self, request, queryset):
        for card in queryset:
            card.unlock_card()
        self.message_user(request, f"{queryset.count()} cards unlocked.")

    unlock_cards.short_description = "Unlock selected cards"


@admin.register(CardTransaction)
class CardTransactionAdmin(admin.ModelAdmin):
    list_display = (
        "transaction_id",
        "card",
        "user",
        "amount",
        "currency",
        "transaction_type",
        "status",
        "transaction_date",
    )
    list_filter = ("transaction_type", "status", "source", "transaction_date")
    search_fields = (
        "transaction_id",
        "card__card_number",
        "user__email",
        "reference_number",
        "authorization_code",
    )
    readonly_fields = ("transaction_id", "created_at", "updated_at")

    fieldsets = (
        (
            "Transaction Information",
            {
                "fields": (
                    "transaction_id",
                    "card",
                    "user",
                    "transaction_type",
                    "amount",
                    "currency",
                    "status",
                    "source",
                )
            },
        ),
        (
            "Merchant Information",
            {"fields": ("merchant_name", "merchant_category", "merchant_id")},
        ),
        ("Location", {"fields": ("location", "latitude", "longitude", "country_code")}),
        ("Reference", {"fields": ("reference_number", "authorization_code")}),
        (
            "Fees",
            {"fields": ("processing_fee", "currency_conversion_fee", "exchange_rate")},
        ),
        (
            "Fraud Detection",
            {"fields": ("fraud_score", "is_fraud_review", "fraud_review_notes")},
        ),
        (
            "Timestamps",
            {
                "fields": (
                    "transaction_date",
                    "completed_date",
                    "created_at",
                    "updated_at",
                ),
                "classes": ("collapse",),
            },
        ),
    )


@admin.register(CardRequest)
class CardRequestAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "request_type",
        "card_type",
        "status",
        "created_at",
        "shipped_date",
        "delivered_date",
    )
    list_filter = ("request_type", "card_type", "status", "created_at")
    search_fields = ("user__email", "user__username", "full_name", "tracking_number")
    readonly_fields = ("created_at", "updated_at")

    fieldsets = (
        (
            "Request Information",
            {"fields": ("user", "request_type", "card_type", "status")},
        ),
        (
            "Personal Information",
            {"fields": ("full_name", "shipping_address", "phone_number")},
        ),
        ("Additional Information", {"fields": ("preferred_design", "notes")}),
        ("Documents", {"fields": ("id_document", "proof_of_address")}),
        (
            "Processing",
            {
                "fields": (
                    "approved_by",
                    "approved_date",
                    "rejection_reason",
                    "rejected_date",
                )
            },
        ),
        (
            "Shipping",
            {
                "fields": (
                    "tracking_number",
                    "shipped_date",
                    "delivered_date",
                    "expected_delivery_date",
                )
            },
        ),
        (
            "Timestamps",
            {"fields": ("created_at", "updated_at"), "classes": ("collapse",)},
        ),
    )

    actions = ["approve_requests", "reject_requests", "ship_requests"]

    def approve_requests(self, request, queryset):
        for req in queryset:
            req.approve(request.user)
        self.message_user(request, f"{queryset.count()} requests approved.")

    approve_requests.short_description = "Approve selected requests"

    def reject_requests(self, request, queryset):
        for req in queryset:
            req.reject("Rejected by admin")
        self.message_user(request, f"{queryset.count()} requests rejected.")

    reject_requests.short_description = "Reject selected requests"

    def ship_requests(self, request, queryset):
        for req in queryset:
            req.ship("TRACK" + str(req.id).zfill(8))
        self.message_user(request, f"{queryset.count()} requests marked as shipped.")

    ship_requests.short_description = "Mark selected as shipped"


@admin.register(CardFee)
class CardFeeAdmin(admin.ModelAdmin):
    list_display = (
        "card",
        "fee_type",
        "amount",
        "currency",
        "is_active",
        "applies_from",
    )
    list_filter = ("fee_type", "is_active", "currency")
    search_fields = ("card__card_number", "card__user__email", "description")
    readonly_fields = ("created_at", "updated_at")
