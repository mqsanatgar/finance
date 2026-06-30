# apps/cards/admin.py
from django.contrib import admin
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html

from .models import (
    Card,
    CardBrand,
    CardFee,
    CardRequest,
    CardStatus,
    CardTransaction,
    CardType,
)


@admin.register(Card)
class CardAdmin(admin.ModelAdmin):
    """
    Comprehensive admin interface for Card model
    """

    # List display fields
    list_display = (
        "masked_card",
        "user_email",
        "card_type_display",
        "card_brand_display",
        "status_display",
        "available_balance_display",
        "expiry_status",
        "is_locked_display",
        "created_at_short",
    )

    # List filters
    list_filter = (
        "card_type",
        "card_brand",
        "status",
        "is_virtual",
        "is_contactless",
        "is_international",
        "created_at",
        "expiry_date",
    )

    # Search fields
    search_fields = (
        "card_number",
        "user__email",
        "user__username",
        "card_holder_name",
        "tracking_number",
    )

    # Read-only fields - Remove 'requested_at' if it doesn't exist
    readonly_fields = (
        "card_number",
        "cvv",
        "created_at",
        "updated_at",
        "last_used_at",
        "failed_attempts",
        "locked_until",
        "daily_spent",
        "last_spent_reset",
    )

    # Fieldsets for organized layout - Remove duplicates
    fieldsets = (
        (
            "Card Information",
            {
                "fields": (
                    ("user", "card_number", "card_holder_name"),
                    ("card_type", "card_brand", "status"),
                    ("expiry_date", "cvv"),
                    ("currency", "is_virtual"),
                ),
                "classes": ("wide",),
            },
        ),
        (
            "Financial Information",
            {
                "fields": (
                    ("credit_limit", "available_balance"),
                    ("daily_limit", "daily_spent"),
                    ("last_spent_reset",),
                ),
                "classes": ("wide",),
            },
        ),
        (
            "Features & Settings",
            {
                "fields": (
                    ("is_contactless", "is_international"),
                    ("notification_email", "notification_sms", "notification_push"),
                ),
                "classes": ("wide",),
            },
        ),
        (
            "Physical Card",
            {
                "fields": (
                    ("physical_card_issued", "tracking_number"),
                    ("physical_card_shipped_at", "physical_card_delivered_at"),
                ),
                "classes": ("collapse", "wide"),
            },
        ),
        (
            "Security",
            {
                "fields": (
                    ("last_used_at", "last_used_ip"),
                    ("failed_attempts", "locked_until"),
                ),
                "classes": ("collapse", "wide"),
            },
        ),
        ("Metadata", {"fields": ("metadata",), "classes": ("collapse",)}),
        (
            "Timestamps",
            {
                "fields": ("created_at", "updated_at"),  # No duplicates
                "classes": ("collapse",),
            },
        ),
    )

    # Actions
    actions = [
        "activate_cards",
        "deactivate_cards",
        "lock_cards",
        "unlock_cards",
        "mark_as_lost",
        "mark_as_stolen",
        "set_as_contactless",
        "set_as_non_contactless",
    ]

    # Custom methods for list display
    def masked_card(self, obj):
        """Display masked card number with color indicator"""
        if obj.card_number:
            masked = obj.mask_card_number()
            status_color = {
                CardStatus.ACTIVE: "green",
                CardStatus.BLOCKED: "red",
                CardStatus.EXPIRED: "orange",
                CardStatus.INACTIVE: "gray",
                CardStatus.PENDING: "blue",
                CardStatus.LOST: "darkorange",
                CardStatus.STOLEN: "darkred",
                CardStatus.CLOSED: "darkgray",
            }.get(obj.status, "black")

            return format_html(
                '<span style="font-family: monospace; color: {};">{}</span>',
                status_color,
                masked,
            )
        return "No card number"

    masked_card.short_description = "Card Number"
    masked_card.admin_order_field = "card_number"

    def user_email(self, obj):
        """Display user email with link to user admin"""
        if obj.user:
            url = reverse("admin:accounts_user_change", args=[obj.user.id])
            return format_html(
                '<a href="{}" style="font-weight: bold;">{}</a>', url, obj.user.email
            )
        return "No user"

    user_email.short_description = "User"
    user_email.admin_order_field = "user__email"

    def card_type_display(self, obj):
        """Display card type with icon"""
        icons = {
            CardType.CREDIT: "💳",
            CardType.DEBIT: "🏦",
            CardType.PREPAID: "💰",
            CardType.VIRTUAL: "🌐",
            CardType.BUSINESS: "🏢",
        }
        icon = icons.get(obj.card_type, "💳")
        return format_html("{} {}", icon, obj.get_card_type_display())

    card_type_display.short_description = "Type"
    card_type_display.admin_order_field = "card_type"

    def card_brand_display(self, obj):
        """Display card brand with color"""
        colors = {
            CardBrand.VISA: "#1A1F71",
            CardBrand.MASTERCARD: "#EB001B",
            CardBrand.AMERICAN_EXPRESS: "#006FCF",
            CardBrand.DISCOVER: "#FF6000",
            CardBrand.UNIONPAY: "#004B87",
            CardBrand.JCB: "#003A70",
        }
        color = colors.get(obj.card_brand, "#000000")
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            obj.get_card_brand_display(),
        )

    card_brand_display.short_description = "Brand"
    card_brand_display.admin_order_field = "card_brand"

    def status_display(self, obj):
        """Display status with color badge"""
        status_colors = {
            CardStatus.ACTIVE: "#10B981",
            CardStatus.INACTIVE: "#6B7280",
            CardStatus.BLOCKED: "#EF4444",
            CardStatus.EXPIRED: "#F59E0B",
            CardStatus.PENDING: "#3B82F6",
            CardStatus.LOST: "#F97316",
            CardStatus.STOLEN: "#DC2626",
            CardStatus.CLOSED: "#4B5563",
        }
        color = status_colors.get(obj.status, "#6B7280")
        return format_html(
            '<span style="background-color: {}; color: white; padding: 2px 8px; '
            'border-radius: 4px; font-weight: bold; font-size: 11px;">{}</span>',
            color,
            obj.get_status_display(),
        )

    status_display.short_description = "Status"
    status_display.admin_order_field = "status"

    def available_balance_display(self, obj):
        """Display available balance with currency"""
        return format_html(
            '<span style="font-weight: bold; color: {};">{} {:.2f}</span>',
            "#10B981" if obj.available_balance >= 0 else "#EF4444",
            obj.currency,
            obj.available_balance,
        )

    available_balance_display.short_description = "Balance"
    available_balance_display.admin_order_field = "available_balance"

    def expiry_status(self, obj):
        """Display expiry status with warning"""
        if obj.is_expired():
            return format_html(
                '<span style="color: #EF4444; font-weight: bold;">⚠️ Expired</span>'
            )
        days_until_expiry = (obj.expiry_date - timezone.now().date()).days
        if days_until_expiry < 30:
            return format_html(
                '<span style="color: #F59E0B;">⚠️ {} days left</span>',
                days_until_expiry,
            )
        return format_html('<span style="color: #10B981;">✅ Valid</span>')

    expiry_status.short_description = "Expiry"

    def is_locked_display(self, obj):
        """Display lock status"""
        if obj.is_locked():
            return format_html(
                '<span style="color: #EF4444;">🔒 Locked until {}</span>',
                (
                    obj.locked_until.strftime("%Y-%m-%d %H:%M")
                    if obj.locked_until
                    else "Indefinitely"
                ),
            )
        return format_html('<span style="color: #10B981;">🔓 Unlocked</span>')

    is_locked_display.short_description = "Lock Status"

    def created_at_short(self, obj):
        """Display created at in short format"""
        return obj.created_at.strftime("%Y-%m-%d %H:%M")

    created_at_short.short_description = "Created"
    created_at_short.admin_order_field = "created_at"

    # Custom actions
    def activate_cards(self, request, queryset):
        updated = queryset.exclude(status=CardStatus.ACTIVE).update(
            status=CardStatus.ACTIVE
        )
        self.message_user(
            request, f"✅ {updated} card(s) activated successfully.", level="SUCCESS"
        )

    activate_cards.short_description = "Activate selected cards"

    def deactivate_cards(self, request, queryset):
        updated = queryset.exclude(status=CardStatus.INACTIVE).update(
            status=CardStatus.INACTIVE
        )
        self.message_user(
            request, f"✅ {updated} card(s) deactivated successfully.", level="SUCCESS"
        )

    deactivate_cards.short_description = "Deactivate selected cards"

    def lock_cards(self, request, queryset):
        count = 0
        for card in queryset:
            if not card.is_locked():
                card.lock_card(duration_minutes=60)
                count += 1
        self.message_user(
            request, f"🔒 {count} card(s) locked for 60 minutes.", level="SUCCESS"
        )

    lock_cards.short_description = "Lock selected cards (60 mins)"

    def unlock_cards(self, request, queryset):
        count = 0
        for card in queryset:
            if card.is_locked():
                card.unlock_card()
                count += 1
        self.message_user(
            request, f"🔓 {count} card(s) unlocked successfully.", level="SUCCESS"
        )

    unlock_cards.short_description = "Unlock selected cards"

    def mark_as_lost(self, request, queryset):
        updated = queryset.filter(
            status__in=[CardStatus.ACTIVE, CardStatus.INACTIVE]
        ).update(status=CardStatus.LOST)
        self.message_user(
            request,
            f"⚠️ {updated} card(s) marked as lost. Please issue replacements.",
            level="WARNING",
        )

    mark_as_lost.short_description = "Mark as Lost"

    def mark_as_stolen(self, request, queryset):
        updated = queryset.filter(
            status__in=[CardStatus.ACTIVE, CardStatus.INACTIVE]
        ).update(status=CardStatus.STOLEN)
        self.message_user(
            request,
            f"🚨 {updated} card(s) marked as stolen. Immediate action required!",
            level="ERROR",
        )

    mark_as_stolen.short_description = "Mark as Stolen"

    def set_as_contactless(self, request, queryset):
        updated = queryset.update(is_contactless=True)
        self.message_user(
            request, f"✅ Contactless enabled for {updated} card(s).", level="SUCCESS"
        )

    set_as_contactless.short_description = "Enable Contactless"

    def set_as_non_contactless(self, request, queryset):
        updated = queryset.update(is_contactless=False)
        self.message_user(
            request, f"✅ Contactless disabled for {updated} card(s).", level="SUCCESS"
        )

    set_as_non_contactless.short_description = "Disable Contactless"

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("user")


@admin.register(CardTransaction)
class CardTransactionAdmin(admin.ModelAdmin):
    """
    Comprehensive admin interface for CardTransaction model
    """

    list_display = (
        "transaction_id",
        "card_masked",
        "user_email",
        "amount_display",
        "transaction_type_display",
        "status_display",
        "merchant_name",
        "transaction_date_short",
    )

    list_filter = (
        "transaction_type",
        "status",
        "source",
        "transaction_date",
        "currency",
    )

    search_fields = (
        "transaction_id",
        "card__card_number",
        "user__email",
        "merchant_name",
        "reference_number",
        "authorization_code",
    )

    # Fixed: Remove 'transaction_date' from readonly_fields if it's in fieldsets
    readonly_fields = ("transaction_id", "created_at", "updated_at", "completed_date")

    # Fixed: Remove duplicate 'transaction_date' from fieldsets
    fieldsets = (
        (
            "Transaction Information",
            {
                "fields": (
                    ("transaction_id", "card", "user"),
                    ("transaction_type", "amount", "currency"),
                    ("status", "source"),
                ),
                "classes": ("wide",),
            },
        ),
        (
            "Merchant Details",
            {
                "fields": (
                    ("merchant_name", "merchant_category"),
                    ("merchant_id", "reference_number"),
                    ("authorization_code",),
                ),
                "classes": ("wide",),
            },
        ),
        (
            "Location",
            {
                "fields": (
                    ("location", "country_code"),
                    ("latitude", "longitude"),
                ),
                "classes": ("collapse", "wide"),
            },
        ),
        (
            "Fees & Charges",
            {
                "fields": (
                    ("processing_fee", "currency_conversion_fee"),
                    ("exchange_rate",),
                ),
                "classes": ("collapse", "wide"),
            },
        ),
        (
            "Fraud Detection",
            {
                "fields": (
                    ("fraud_score", "is_fraud_review"),
                    ("fraud_review_notes",),
                ),
                "classes": ("collapse", "wide"),
            },
        ),
        ("Metadata", {"fields": ("metadata",), "classes": ("collapse",)}),
        (
            "Timestamps",
            {
                "fields": (
                    "transaction_date",
                    "completed_date",
                    "created_at",
                    "updated_at",
                ),  # No duplicates
                "classes": ("collapse",),
            },
        ),
    )

    actions = [
        "mark_as_completed",
        "mark_as_failed",
        "mark_as_cancelled",
        "mark_for_fraud_review",
    ]

    def card_masked(self, obj):
        if obj.card:
            return obj.card.mask_card_number()
        return "No card"

    card_masked.short_description = "Card"
    card_masked.admin_order_field = "card__card_number"

    def user_email(self, obj):
        if obj.user:
            return obj.user.email
        return "No user"

    user_email.short_description = "User"
    user_email.admin_order_field = "user__email"

    def amount_display(self, obj):
        color = (
            "#10B981" if obj.transaction_type in ["deposit", "refund"] else "#EF4444"
        )
        sign = "+" if obj.transaction_type in ["deposit", "refund"] else "-"
        return format_html(
            '<span style="color: {}; font-weight: bold;">{} {} {:.2f}</span>',
            color,
            sign,
            obj.currency,
            obj.amount,
        )

    amount_display.short_description = "Amount"
    amount_display.admin_order_field = "amount"

    def transaction_type_display(self, obj):
        icons = {
            "purchase": "🛍️",
            "withdrawal": "🏧",
            "deposit": "💰",
            "transfer": "🔄",
            "refund": "↩️",
            "fee": "💸",
            "interest": "📈",
            "reversal": "🔁",
        }
        icon = icons.get(obj.transaction_type, "💳")
        return format_html("{} {}", icon, obj.get_transaction_type_display())

    transaction_type_display.short_description = "Type"
    transaction_type_display.admin_order_field = "transaction_type"

    def status_display(self, obj):
        status_colors = {
            "pending": "#F59E0B",
            "processing": "#3B82F6",
            "completed": "#10B981",
            "failed": "#EF4444",
            "cancelled": "#6B7280",
            "refunded": "#8B5CF6",
            "declined": "#DC2626",
        }
        color = status_colors.get(obj.status, "#6B7280")
        return format_html(
            '<span style="background-color: {}; color: white; padding: 2px 8px; '
            'border-radius: 4px; font-weight: bold; font-size: 11px;">{}</span>',
            color,
            obj.get_status_display(),
        )

    status_display.short_description = "Status"
    status_display.admin_order_field = "status"

    def transaction_date_short(self, obj):
        return obj.transaction_date.strftime("%Y-%m-%d %H:%M")

    transaction_date_short.short_description = "Date"
    transaction_date_short.admin_order_field = "transaction_date"

    def mark_as_completed(self, request, queryset):
        count = 0
        for transaction in queryset.filter(status="pending"):
            transaction.status = "completed"
            transaction.completed_date = timezone.now()
            transaction.save()
            count += 1
        self.message_user(
            request, f"✅ {count} transaction(s) marked as completed.", level="SUCCESS"
        )

    mark_as_completed.short_description = "Mark as Completed"

    def mark_as_failed(self, request, queryset):
        updated = queryset.update(status="failed")
        self.message_user(
            request, f"❌ {updated} transaction(s) marked as failed.", level="ERROR"
        )

    mark_as_failed.short_description = "Mark as Failed"

    def mark_as_cancelled(self, request, queryset):
        updated = queryset.update(status="cancelled")
        self.message_user(
            request,
            f"⚠️ {updated} transaction(s) marked as cancelled.",
            level="WARNING",
        )

    mark_as_cancelled.short_description = "Mark as Cancelled"

    def mark_for_fraud_review(self, request, queryset):
        updated = queryset.update(is_fraud_review=True)
        self.message_user(
            request,
            f"🔍 {updated} transaction(s) marked for fraud review.",
            level="WARNING",
        )

    mark_for_fraud_review.short_description = "Mark for Fraud Review"

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("card", "user")


@admin.register(CardRequest)
class CardRequestAdmin(admin.ModelAdmin):
    """
    Comprehensive admin interface for CardRequest model
    """

    list_display = (
        "id",
        "user_email",
        "request_type_display",
        "card_type_display",
        "status_display",
        "tracking_number",
        "created_at_short",
    )

    list_filter = ("request_type", "card_type", "status", "created_at")

    search_fields = (
        "user__email",
        "user__username",
        "full_name",
        "tracking_number",
        "phone_number",
    )

    # Fixed: Remove 'requested_at' as it doesn't exist in the model
    readonly_fields = ("created_at", "updated_at")

    # Fixed: Remove duplicate fields in fieldsets
    fieldsets = (
        (
            "Request Information",
            {
                "fields": (
                    ("user", "request_type", "card_type"),
                    ("status",),
                ),
                "classes": ("wide",),
            },
        ),
        (
            "Personal Information",
            {
                "fields": (
                    ("full_name", "phone_number"),
                    ("shipping_address",),
                ),
                "classes": ("wide",),
            },
        ),
        (
            "Additional Details",
            {
                "fields": (
                    ("preferred_design", "notes"),
                    ("id_document", "proof_of_address"),
                ),
                "classes": ("wide",),
            },
        ),
        (
            "Processing",
            {
                "fields": (
                    ("approved_by", "approved_date"),
                    ("rejection_reason", "rejected_date"),
                ),
                "classes": ("collapse", "wide"),
            },
        ),
        (
            "Shipping",
            {
                "fields": (
                    ("tracking_number", "shipped_date"),
                    ("delivered_date", "expected_delivery_date"),
                ),
                "classes": ("collapse", "wide"),
            },
        ),
        ("Metadata", {"fields": ("metadata",), "classes": ("collapse",)}),
        (
            "Timestamps",
            {
                "fields": ("created_at", "updated_at"),  # No duplicates
                "classes": ("collapse",),
            },
        ),
    )

    actions = [
        "approve_requests",
        "reject_requests",
        "mark_as_shipped",
        "mark_as_delivered",
        "cancel_requests",
    ]

    def user_email(self, obj):
        if obj.user:
            url = reverse("admin:accounts_user_change", args=[obj.user.id])
            return format_html(
                '<a href="{}" style="font-weight: bold;">{}</a>', url, obj.user.email
            )
        return "No user"

    user_email.short_description = "User"
    user_email.admin_order_field = "user__email"

    def request_type_display(self, obj):
        icons = {
            "new": "🆕",
            "replacement": "🔄",
            "upgrade": "⬆️",
            "additional": "➕",
        }
        icon = icons.get(obj.request_type, "📋")
        return format_html("{} {}", icon, obj.get_request_type_display())

    request_type_display.short_description = "Type"
    request_type_display.admin_order_field = "request_type"

    def card_type_display(self, obj):
        return obj.get_card_type_display()

    card_type_display.short_description = "Card Type"
    card_type_display.admin_order_field = "card_type"

    def status_display(self, obj):
        status_colors = {
            "pending": "#F59E0B",
            "approved": "#10B981",
            "rejected": "#EF4444",
            "processing": "#3B82F6",
            "shipped": "#8B5CF6",
            "delivered": "#06B6D4",
            "cancelled": "#6B7280",
        }
        color = status_colors.get(obj.status, "#6B7280")
        return format_html(
            '<span style="background-color: {}; color: white; padding: 2px 8px; '
            'border-radius: 4px; font-weight: bold; font-size: 11px;">{}</span>',
            color,
            obj.get_status_display(),
        )

    status_display.short_description = "Status"
    status_display.admin_order_field = "status"

    def created_at_short(self, obj):
        return obj.created_at.strftime("%Y-%m-%d %H:%M")

    created_at_short.short_description = "Created"
    created_at_short.admin_order_field = "created_at"

    def approve_requests(self, request, queryset):
        count = 0
        for req in queryset.filter(status__in=["pending", "processing"]):
            req.approve(request.user)
            count += 1
        self.message_user(
            request, f"✅ {count} request(s) approved successfully.", level="SUCCESS"
        )

    approve_requests.short_description = "Approve selected requests"

    def reject_requests(self, request, queryset):
        count = 0
        for req in queryset.filter(status__in=["pending", "processing"]):
            req.reject("Rejected by admin")
            count += 1
        self.message_user(request, f"❌ {count} request(s) rejected.", level="ERROR")

    reject_requests.short_description = "Reject selected requests"

    def mark_as_shipped(self, request, queryset):
        count = 0
        for req in queryset.filter(status__in=["approved", "processing"]):
            tracking = f"TRACK{req.id:08d}"
            req.ship(tracking)
            count += 1
        self.message_user(
            request,
            f"📦 {count} request(s) marked as shipped with tracking numbers.",
            level="SUCCESS",
        )

    mark_as_shipped.short_description = "Mark as Shipped"

    def mark_as_delivered(self, request, queryset):
        count = 0
        for req in queryset.filter(status="shipped"):
            req.deliver()
            count += 1
        self.message_user(
            request, f"✅ {count} request(s) marked as delivered.", level="SUCCESS"
        )

    mark_as_delivered.short_description = "Mark as Delivered"

    def cancel_requests(self, request, queryset):
        updated = queryset.exclude(status__in=["delivered", "cancelled"]).update(
            status="cancelled"
        )
        self.message_user(
            request, f"❌ {updated} request(s) cancelled.", level="WARNING"
        )

    cancel_requests.short_description = "Cancel selected requests"

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("user", "approved_by")


@admin.register(CardFee)
class CardFeeAdmin(admin.ModelAdmin):
    """
    Admin interface for CardFee model
    """

    list_display = (
        "id",
        "card_masked",
        "fee_type_display",
        "amount_display",
        "is_active_display",
        "applies_from",
        "applies_until",
    )

    list_filter = ("fee_type", "is_active", "currency", "applies_from")

    search_fields = ("card__card_number", "card__user__email", "description")

    readonly_fields = ("created_at", "updated_at")

    fieldsets = (
        (
            "Fee Information",
            {
                "fields": (
                    ("card", "fee_type"),
                    ("amount", "currency"),
                    ("is_percentage", "percentage_rate"),
                    ("is_active",),
                ),
                "classes": ("wide",),
            },
        ),
        (
            "Validity Period",
            {"fields": (("applies_from", "applies_until"),), "classes": ("wide",)},
        ),
        ("Description", {"fields": ("description",), "classes": ("wide",)}),
        (
            "Timestamps",
            {"fields": ("created_at", "updated_at"), "classes": ("collapse",)},
        ),
    )

    def card_masked(self, obj):
        if obj.card:
            return obj.card.mask_card_number()
        return "No card"

    card_masked.short_description = "Card"
    card_masked.admin_order_field = "card__card_number"

    def fee_type_display(self, obj):
        icons = {
            "annual": "📅",
            "transaction": "💳",
            "atm": "🏧",
            "foreign": "🌍",
            "overdraft": "⚠️",
            "late": "⏰",
            "replacement": "🔄",
        }
        icon = icons.get(obj.fee_type, "💰")
        return format_html("{} {}", icon, obj.get_fee_type_display())

    fee_type_display.short_description = "Fee Type"
    fee_type_display.admin_order_field = "fee_type"

    def amount_display(self, obj):
        if obj.is_percentage:
            return format_html("{}% of transaction", obj.percentage_rate)
        return format_html("{} {:.2f}", obj.currency, obj.amount)

    amount_display.short_description = "Amount"

    def is_active_display(self, obj):
        if obj.is_active:
            return format_html('<span style="color: #10B981;">✅ Active</span>')
        return format_html('<span style="color: #6B7280;">❌ Inactive</span>')

    is_active_display.short_description = "Status"
    is_active_display.admin_order_field = "is_active"

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("card")
