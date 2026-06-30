# apps/transactions/admin.py
import csv

from django.contrib import admin
from django.http import HttpResponse
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html

from .models import (
    BudgetAlert,
    RecurringTransaction,
    Transaction,
    TransactionAttachment,
    TransactionNote,
    TransactionSplit,
    TransactionStatus,
)


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    """
    Comprehensive admin interface for Transaction model
    """

    # List display fields
    list_display = (
        "transaction_id_short",
        "user_email",
        "category_display",
        "amount_display",
        "transaction_type_display",
        "status_display",
        "payment_method_display",
        "merchant_name_short",
        "transaction_date_short",
        "is_recurring_display",
    )

    # List filters
    list_filter = (
        "transaction_type",
        "status",
        "payment_method",
        "is_recurring",
        "transaction_date",
        "created_at",
        "currency",
    )

    # Search fields
    search_fields = (
        "transaction_id",
        "user__email",
        "user__username",
        "description",
        "notes",
        "merchant_name",
        "reference_number",
        "authorization_code",
    )

    # Read-only fields
    readonly_fields = (
        "transaction_id",
        "created_at",
        "updated_at",
        "completed_date",
        "recurring_next_date",
    )

    # Fieldsets for organized layout
    fieldsets = (
        (
            "Transaction Information",
            {
                "fields": (
                    ("transaction_id", "user", "status"),
                    ("transaction_type", "amount", "currency"),
                    ("transaction_date", "completed_date"),
                ),
                "classes": ("wide",),
            },
        ),
        (
            "Categorization",
            {
                "fields": (
                    ("category", "card"),
                    ("tags",),
                ),
                "classes": ("wide",),
            },
        ),
        (
            "Description & Notes",
            {"fields": (("description", "notes"),), "classes": ("wide",)},
        ),
        (
            "Merchant Information",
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
            "Payment Information",
            {
                "fields": (
                    ("payment_method", "location"),
                    ("country_code",),
                    ("latitude", "longitude"),
                ),
                "classes": ("wide",),
            },
        ),
        (
            "Recurring Information",
            {
                "fields": (
                    ("is_recurring", "recurring_frequency"),
                    ("recurring_end_date", "recurring_next_date"),
                    ("parent_transaction",),
                ),
                "classes": ("collapse", "wide"),
            },
        ),
        (
            "Attachments & Metadata",
            {"fields": (("attachments", "metadata"),), "classes": ("collapse",)},
        ),
        (
            "Timestamps",
            {"fields": ("created_at", "updated_at"), "classes": ("collapse",)},
        ),
    )

    # Inlines
    inlines = []

    # Actions
    actions = [
        "mark_as_completed",
        "mark_as_pending",
        "mark_as_failed",
        "mark_as_cancelled",
        "mark_as_refunded",
        "export_selected_csv",
        "mark_for_review",
    ]

    # ========== CUSTOM LIST DISPLAY METHODS ==========

    def transaction_id_short(self, obj):
        """Display shortened transaction ID"""
        return format_html(
            '<span style="font-family: monospace; font-size: 12px;">{}</span>',
            obj.transaction_id[:15],
        )

    transaction_id_short.short_description = "ID"
    transaction_id_short.admin_order_field = "transaction_id"

    def user_email(self, obj):
        """Display user email with link to user admin"""
        if obj.user:
            url = reverse("admin:accounts_user_change", args=[obj.user.id])
            return format_html(
                '<a href="{}" style="font-weight: bold; color: #1a73e8;">{}</a>',
                url,
                obj.user.email,
            )
        return "No user"

    user_email.short_description = "User"
    user_email.admin_order_field = "user__email"

    def category_display(self, obj):
        """Display category with color and emoji"""
        if obj.category:
            color = obj.category.color or "#6B7280"
            emoji = obj.category.emoji or "📌"
            return format_html(
                '<span style="background-color: {}; color: white; padding: 2px 6px; '
                'border-radius: 4px; font-size: 11px;">{} {}</span>',
                color,
                emoji,
                obj.category.name[:15],
            )
        return format_html(
            '<span style="color: #6B7280; font-style: italic;">Uncategorized</span>'
        )

    category_display.short_description = "Category"
    category_display.admin_order_field = "category__name"

    def amount_display(self, obj):
        """Display amount with currency and color"""
        if obj.transaction_type == "income":
            color = "#10B981"  # Green
            sign = "+"
        elif obj.transaction_type == "expense":
            color = "#EF4444"  # Red
            sign = "-"
        elif obj.transaction_type == "transfer":
            color = "#3B82F6"  # Blue
            sign = "↔"
        elif obj.transaction_type == "savings":
            color = "#8B5CF6"  # Purple
            sign = "↑"
        else:
            color = "#6B7280"  # Gray
            sign = "•"

        return format_html(
            '<span style="color: {}; font-weight: bold; font-size: 14px;">{} {} {:.2f}</span>',
            color,
            sign,
            obj.currency,
            obj.amount,
        )

    amount_display.short_description = "Amount"
    amount_display.admin_order_field = "amount"

    def transaction_type_display(self, obj):
        """Display transaction type with icon"""
        icons = {
            "income": "💰",
            "expense": "💸",
            "transfer": "🔄",
            "savings": "🏦",
            "investment": "📈",
        }
        icon = icons.get(obj.transaction_type, "💳")
        return format_html(
            '{} <span style="font-weight: 500;">{}</span>',
            icon,
            obj.get_transaction_type_display(),
        )

    transaction_type_display.short_description = "Type"
    transaction_type_display.admin_order_field = "transaction_type"

    def status_display(self, obj):
        """Display status with color badge"""
        status_colors = {
            TransactionStatus.PENDING: "#F59E0B",
            TransactionStatus.PROCESSING: "#3B82F6",
            TransactionStatus.COMPLETED: "#10B981",
            TransactionStatus.FAILED: "#EF4444",
            TransactionStatus.CANCELLED: "#6B7280",
            TransactionStatus.REFUNDED: "#8B5CF6",
            TransactionStatus.DECLINED: "#DC2626",
            TransactionStatus.SCHEDULED: "#06B6D4",
        }
        color = status_colors.get(obj.status, "#6B7280")
        return format_html(
            '<span style="background-color: {}; color: white; padding: 2px 10px; '
            "border-radius: 12px; font-weight: bold; font-size: 11px; "
            'text-transform: uppercase;">{}</span>',
            color,
            obj.get_status_display(),
        )

    status_display.short_description = "Status"
    status_display.admin_order_field = "status"

    def payment_method_display(self, obj):
        """Display payment method with icon"""
        icons = {
            "card": "💳",
            "bank_transfer": "🏦",
            "cash": "💵",
            "cheque": "📝",
            "digital_wallet": "📱",
            "crypto": "₿",
            "other": "📌",
        }
        icon = icons.get(obj.payment_method, "💳")
        return format_html("{} {}", icon, obj.get_payment_method_display())

    payment_method_display.short_description = "Method"
    payment_method_display.admin_order_field = "payment_method"

    def merchant_name_short(self, obj):
        """Display truncated merchant name"""
        if obj.merchant_name:
            return obj.merchant_name[:25] + (
                "..." if len(obj.merchant_name) > 25 else ""
            )
        return format_html('<span style="color: #6B7280;">-</span>')

    merchant_name_short.short_description = "Merchant"
    merchant_name_short.admin_order_field = "merchant_name"

    def transaction_date_short(self, obj):
        """Display transaction date in short format"""
        return obj.transaction_date.strftime("%Y-%m-%d %H:%M")

    transaction_date_short.short_description = "Date"
    transaction_date_short.admin_order_field = "transaction_date"

    def is_recurring_display(self, obj):
        """Display recurring status"""
        if obj.is_recurring:
            return format_html(
                '<span style="color: #8B5CF6;">🔄 {}',
                (
                    obj.get_recurring_frequency_display()
                    if obj.recurring_frequency
                    else "Recurring"
                ),
            )
        return format_html('<span style="color: #6B7280;">-</span>')

    is_recurring_display.short_description = "Recurring"
    is_recurring_display.admin_order_field = "is_recurring"

    # ========== CUSTOM ACTIONS ==========

    def mark_as_completed(self, request, queryset):
        """Mark selected transactions as completed"""
        count = 0
        for transaction in queryset.filter(status__in=["pending", "processing"]):
            transaction.status = TransactionStatus.COMPLETED
            transaction.completed_date = timezone.now()
            transaction.save()
            count += 1
        self.message_user(
            request, f"✅ {count} transaction(s) marked as completed.", level="SUCCESS"
        )

    mark_as_completed.short_description = "Mark as Completed"

    def mark_as_pending(self, request, queryset):
        """Mark selected transactions as pending"""
        updated = queryset.exclude(status="pending").update(status="pending")
        self.message_user(
            request, f"⏳ {updated} transaction(s) marked as pending.", level="SUCCESS"
        )

    mark_as_pending.short_description = "Mark as Pending"

    def mark_as_failed(self, request, queryset):
        """Mark selected transactions as failed"""
        updated = queryset.update(status="failed")
        self.message_user(
            request, f"❌ {updated} transaction(s) marked as failed.", level="ERROR"
        )

    mark_as_failed.short_description = "Mark as Failed"

    def mark_as_cancelled(self, request, queryset):
        """Mark selected transactions as cancelled"""
        updated = queryset.exclude(status__in=["completed", "cancelled"]).update(
            status="cancelled"
        )
        self.message_user(
            request,
            f"⚠️ {updated} transaction(s) marked as cancelled.",
            level="WARNING",
        )

    mark_as_cancelled.short_description = "Mark as Cancelled"

    def mark_as_refunded(self, request, queryset):
        """Mark selected transactions as refunded"""
        count = 0
        for transaction in queryset.filter(status="completed"):
            transaction.status = "refunded"
            transaction.save()
            count += 1
        self.message_user(
            request, f"↩️ {count} transaction(s) marked as refunded.", level="SUCCESS"
        )

    mark_as_refunded.short_description = "Mark as Refunded"

    def mark_for_review(self, request, queryset):
        """Mark transactions for review"""
        updated = queryset.update(
            metadata=models.F("metadata")
            | {"review": True, "review_date": str(timezone.now())}
        )
        self.message_user(
            request, f"🔍 {updated} transaction(s) marked for review.", level="WARNING"
        )

    mark_for_review.short_description = "Mark for Review"

    def export_selected_csv(self, request, queryset):
        """Export selected transactions as CSV"""
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = (
            f'attachment; filename="transactions_export_{timezone.now().strftime("%Y%m%d_%H%M%S")}.csv"'
        )

        writer = csv.writer(response)
        writer.writerow(
            [
                "Transaction ID",
                "Date",
                "Type",
                "Amount",
                "Currency",
                "Category",
                "Card",
                "Merchant",
                "Description",
                "Status",
                "Payment Method",
                "Location",
                "Reference",
            ]
        )

        for transaction in queryset:
            writer.writerow(
                [
                    transaction.transaction_id,
                    transaction.transaction_date.strftime("%Y-%m-%d %H:%M"),
                    transaction.get_transaction_type_display(),
                    transaction.amount,
                    transaction.currency,
                    transaction.category.name if transaction.category else "",
                    transaction.card.mask_card_number() if transaction.card else "",
                    transaction.merchant_name,
                    transaction.description[:100],
                    transaction.get_status_display(),
                    transaction.get_payment_method_display(),
                    transaction.location,
                    transaction.reference_number,
                ]
            )

        self.message_user(request, f"📊 Exported {queryset.count()} transactions.")
        return response

    export_selected_csv.short_description = "Export Selected as CSV"

    # ========== ADDITIONAL METHODS ==========

    def get_queryset(self, request):
        """Optimize queryset with select_related"""
        return super().get_queryset(request).select_related("user", "category", "card")

    def get_actions(self, request):
        """Customize actions based on user permissions"""
        actions = super().get_actions(request)
        if not request.user.is_superuser:
            # Remove sensitive actions for non-superusers
            actions.pop("mark_as_refunded", None)
            actions.pop("mark_for_review", None)
        return actions


@admin.register(TransactionSplit)
class TransactionSplitAdmin(admin.ModelAdmin):
    """
    Admin interface for Transaction Split model
    """

    list_display = (
        "id",
        "transaction_id_short",
        "category_display",
        "amount_display",
        "percentage_display",
        "description_short",
    )

    list_filter = ("created_at", "category__category_type")

    search_fields = (
        "transaction__transaction_id",
        "transaction__user__email",
        "category__name",
        "description",
    )

    readonly_fields = ("created_at", "updated_at")

    fieldsets = (
        (
            "Split Information",
            {
                "fields": (
                    ("transaction", "category"),
                    ("amount", "percentage"),
                    ("description",),
                ),
                "classes": ("wide",),
            },
        ),
        ("Metadata", {"fields": ("metadata",), "classes": ("collapse",)}),
        (
            "Timestamps",
            {"fields": ("created_at", "updated_at"), "classes": ("collapse",)},
        ),
    )

    def transaction_id_short(self, obj):
        """Display transaction ID"""
        if obj.transaction:
            return obj.transaction.transaction_id[:15]
        return "-"

    transaction_id_short.short_description = "Transaction ID"

    def category_display(self, obj):
        """Display category with color"""
        if obj.category:
            color = obj.category.color or "#6B7280"
            return format_html(
                '<span style="background-color: {}; color: white; padding: 2px 6px; '
                'border-radius: 4px; font-size: 11px;">{}</span>',
                color,
                obj.category.name,
            )
        return "-"

    category_display.short_description = "Category"

    def amount_display(self, obj):
        """Display amount"""
        return format_html(
            '<span style="font-weight: bold;">${:.2f}</span>', obj.amount
        )

    amount_display.short_description = "Amount"

    def percentage_display(self, obj):
        """Display percentage"""
        if obj.percentage:
            return f"{obj.percentage}%"
        return "-"

    percentage_display.short_description = "%"

    def description_short(self, obj):
        """Display truncated description"""
        if obj.description:
            return obj.description[:30] + ("..." if len(obj.description) > 30 else "")
        return "-"

    description_short.short_description = "Description"

    def get_queryset(self, request):
        """Optimize queryset with select_related"""
        return super().get_queryset(request).select_related("transaction", "category")


@admin.register(RecurringTransaction)
class RecurringTransactionAdmin(admin.ModelAdmin):
    """
    Admin interface for Recurring Transaction model
    """

    list_display = (
        "name",
        "user_email",
        "amount_display",
        "frequency_display",
        "next_date_display",
        "is_active_display",
        "last_processed_display",
    )

    list_filter = (
        "frequency",
        "is_active",
        "transaction_type",
        "start_date",
        "end_date",
    )

    search_fields = ("name", "description", "user__email", "user__username")

    readonly_fields = ("created_at", "updated_at", "last_processed")

    fieldsets = (
        (
            "Recurring Transaction Information",
            {
                "fields": (
                    ("name", "user"),
                    ("description",),
                    ("transaction_type", "amount", "currency"),
                ),
                "classes": ("wide",),
            },
        ),
        ("Categorization", {"fields": (("category", "card"),), "classes": ("wide",)}),
        (
            "Schedule",
            {
                "fields": (
                    ("frequency", "start_date"),
                    ("end_date", "next_date"),
                    ("is_active", "last_processed"),
                ),
                "classes": ("wide",),
            },
        ),
        ("Metadata", {"fields": ("metadata",), "classes": ("collapse",)}),
        (
            "Timestamps",
            {"fields": ("created_at", "updated_at"), "classes": ("collapse",)},
        ),
    )

    actions = ["activate_recurring", "deactivate_recurring", "process_now"]

    def user_email(self, obj):
        """Display user email"""
        if obj.user:
            url = reverse("admin:accounts_user_change", args=[obj.user.id])
            return format_html(
                '<a href="{}" style="font-weight: bold;">{}</a>', url, obj.user.email
            )
        return "No user"

    user_email.short_description = "User"
    user_email.admin_order_field = "user__email"

    def amount_display(self, obj):
        """Display amount with currency"""
        return format_html(
            '<span style="font-weight: bold; color: #1a73e8;">{} {:.2f}</span>',
            obj.currency,
            obj.amount,
        )

    amount_display.short_description = "Amount"

    def frequency_display(self, obj):
        """Display frequency with icon"""
        icons = {
            "daily": "📅",
            "weekly": "📆",
            "biweekly": "📅",
            "monthly": "📅",
            "quarterly": "📅",
            "yearly": "📆",
            "custom": "⚙️",
        }
        icon = icons.get(obj.frequency, "📅")
        return format_html("{} {}", icon, obj.get_frequency_display())

    frequency_display.short_description = "Frequency"
    frequency_display.admin_order_field = "frequency"

    def next_date_display(self, obj):
        """Display next date with color"""
        if obj.next_date:
            is_overdue = obj.next_date < timezone.now()
            color = "#EF4444" if is_overdue else "#10B981"
            return format_html(
                '<span style="color: {};">{}</span>',
                color,
                obj.next_date.strftime("%Y-%m-%d %H:%M"),
            )
        return "-"

    next_date_display.short_description = "Next Date"
    next_date_display.admin_order_field = "next_date"

    def is_active_display(self, obj):
        """Display active status"""
        if obj.is_active:
            return format_html('<span style="color: #10B981;">✅ Active</span>')
        return format_html('<span style="color: #6B7280;">❌ Inactive</span>')

    is_active_display.short_description = "Status"
    is_active_display.admin_order_field = "is_active"

    def last_processed_display(self, obj):
        """Display last processed date"""
        if obj.last_processed:
            return obj.last_processed.strftime("%Y-%m-%d %H:%M")
        return format_html('<span style="color: #6B7280;">Never</span>')

    last_processed_display.short_description = "Last Processed"

    def activate_recurring(self, request, queryset):
        """Activate selected recurring transactions"""
        updated = queryset.update(is_active=True)
        self.message_user(
            request,
            f"✅ {updated} recurring transaction(s) activated.",
            level="SUCCESS",
        )

    activate_recurring.short_description = "Activate Selected"

    def deactivate_recurring(self, request, queryset):
        """Deactivate selected recurring transactions"""
        updated = queryset.update(is_active=False)
        self.message_user(
            request,
            f"❌ {updated} recurring transaction(s) deactivated.",
            level="WARNING",
        )

    deactivate_recurring.short_description = "Deactivate Selected"

    def process_now(self, request, queryset):
        """Process selected recurring transactions immediately"""
        count = 0
        for recurring in queryset.filter(is_active=True):
            transaction = recurring.process()
            if transaction:
                count += 1
        self.message_user(
            request, f"🔄 {count} recurring transaction(s) processed.", level="SUCCESS"
        )

    process_now.short_description = "Process Now"

    def get_queryset(self, request):
        """Optimize queryset with select_related"""
        return super().get_queryset(request).select_related("user", "category", "card")


@admin.register(BudgetAlert)
class BudgetAlertAdmin(admin.ModelAdmin):
    """
    Admin interface for Budget Alert model
    """

    list_display = (
        "id",
        "user_email",
        "category_display",
        "alert_type_display",
        "message_short",
        "is_read_display",
        "is_dismissed_display",
        "sent_at_short",
    )

    list_filter = ("alert_type", "is_read", "is_dismissed", "sent_at", "created_at")

    search_fields = ("user__email", "user__username", "message", "category__name")

    readonly_fields = ("sent_at", "created_at", "updated_at")

    fieldsets = (
        (
            "Alert Information",
            {
                "fields": (
                    ("user", "category"),
                    ("alert_type", "message"),
                ),
                "classes": ("wide",),
            },
        ),
        ("Status", {"fields": (("is_read", "is_dismissed"),), "classes": ("wide",)}),
        ("Data", {"fields": ("data",), "classes": ("collapse",)}),
        (
            "Timestamps",
            {
                "fields": ("sent_at", "created_at", "updated_at"),
                "classes": ("collapse",),
            },
        ),
    )

    actions = ["mark_as_read", "mark_as_unread", "dismiss_alerts", "undismiss_alerts"]

    def user_email(self, obj):
        """Display user email"""
        if obj.user:
            url = reverse("admin:accounts_user_change", args=[obj.user.id])
            return format_html(
                '<a href="{}" style="font-weight: bold;">{}</a>', url, obj.user.email
            )
        return "No user"

    user_email.short_description = "User"
    user_email.admin_order_field = "user__email"

    def category_display(self, obj):
        """Display category"""
        if obj.category:
            color = obj.category.color or "#6B7280"
            return format_html(
                '<span style="background-color: {}; color: white; padding: 2px 6px; '
                'border-radius: 4px; font-size: 11px;">{}</span>',
                color,
                obj.category.name,
            )
        return format_html('<span style="color: #6B7280;">-</span>')

    category_display.short_description = "Category"

    def alert_type_display(self, obj):
        """Display alert type with icon"""
        icons = {
            "budget_exceeded": "🚨",
            "budget_warning": "⚠️",
            "budget_reset": "🔄",
            "spending_limit": "📊",
        }
        icon = icons.get(obj.alert_type, "📌")
        return format_html("{} {}", icon, obj.get_alert_type_display())

    alert_type_display.short_description = "Type"

    def message_short(self, obj):
        """Display truncated message"""
        if obj.message:
            return obj.message[:50] + ("..." if len(obj.message) > 50 else "")
        return "-"

    message_short.short_description = "Message"

    def is_read_display(self, obj):
        """Display read status"""
        if obj.is_read:
            return format_html("✅ Yes")
        return format_html("❌ No")

    is_read_display.short_description = "Read"

    def is_dismissed_display(self, obj):
        """Display dismissed status"""
        if obj.is_dismissed:
            return format_html("✅ Yes")
        return format_html("❌ No")

    is_dismissed_display.short_description = "Dismissed"

    def sent_at_short(self, obj):
        """Display sent at in short format"""
        return obj.sent_at.strftime("%Y-%m-%d %H:%M")

    sent_at_short.short_description = "Sent"
    sent_at_short.admin_order_field = "sent_at"

    def mark_as_read(self, request, queryset):
        """Mark alerts as read"""
        updated = queryset.update(is_read=True)
        self.message_user(
            request, f"✅ {updated} alert(s) marked as read.", level="SUCCESS"
        )

    mark_as_read.short_description = "Mark as Read"

    def mark_as_unread(self, request, queryset):
        """Mark alerts as unread"""
        updated = queryset.update(is_read=False)
        self.message_user(
            request, f"✅ {updated} alert(s) marked as unread.", level="SUCCESS"
        )

    mark_as_unread.short_description = "Mark as Unread"

    def dismiss_alerts(self, request, queryset):
        """Dismiss selected alerts"""
        updated = queryset.update(is_dismissed=True)
        self.message_user(request, f"✅ {updated} alert(s) dismissed.", level="SUCCESS")

    dismiss_alerts.short_description = "Dismiss Selected"

    def undismiss_alerts(self, request, queryset):
        """Undismiss selected alerts"""
        updated = queryset.update(is_dismissed=False)
        self.message_user(
            request, f"✅ {updated} alert(s) undismissed.", level="SUCCESS"
        )

    undismiss_alerts.short_description = "Undismiss Selected"

    def get_queryset(self, request):
        """Optimize queryset with select_related"""
        return super().get_queryset(request).select_related("user", "category")


@admin.register(TransactionAttachment)
class TransactionAttachmentAdmin(admin.ModelAdmin):
    """
    Admin interface for Transaction Attachment model
    """

    list_display = (
        "id",
        "transaction_id_short",
        "file_name",
        "file_size_display",
        "created_at_short",
    )

    list_filter = ("created_at", "file_type")

    search_fields = (
        "file_name",
        "transaction__transaction_id",
        "transaction__user__email",
        "description",
    )

    readonly_fields = ("created_at", "updated_at")

    fieldsets = (
        (
            "Attachment Information",
            {
                "fields": (
                    ("transaction", "file"),
                    ("file_name", "file_type"),
                    ("file_size", "description"),
                ),
                "classes": ("wide",),
            },
        ),
        ("Metadata", {"fields": ("metadata",), "classes": ("collapse",)}),
        (
            "Timestamps",
            {"fields": ("created_at", "updated_at"), "classes": ("collapse",)},
        ),
    )

    def transaction_id_short(self, obj):
        """Display transaction ID"""
        if obj.transaction:
            return obj.transaction.transaction_id[:15]
        return "-"

    transaction_id_short.short_description = "Transaction"

    def file_size_display(self, obj):
        """Display file size in human readable format"""
        if obj.file_size:
            for unit in ["B", "KB", "MB", "GB"]:
                if obj.file_size < 1024:
                    return f"{obj.file_size:.2f} {unit}"
                obj.file_size /= 1024
        return "-"

    file_size_display.short_description = "Size"

    def created_at_short(self, obj):
        """Display created at in short format"""
        return obj.created_at.strftime("%Y-%m-%d %H:%M")

    created_at_short.short_description = "Created"


@admin.register(TransactionNote)
class TransactionNoteAdmin(admin.ModelAdmin):
    """
    Admin interface for Transaction Note model
    """

    list_display = (
        "id",
        "transaction_id_short",
        "user_email",
        "content_short",
        "is_private_display",
        "created_at_short",
    )

    list_filter = ("is_private", "created_at")

    search_fields = (
        "content",
        "transaction__transaction_id",
        "user__email",
        "user__username",
    )

    readonly_fields = ("created_at", "updated_at")

    fieldsets = (
        (
            "Note Information",
            {
                "fields": (
                    ("transaction", "user"),
                    ("content",),
                    ("is_private",),
                ),
                "classes": ("wide",),
            },
        ),
        ("Metadata", {"fields": ("metadata",), "classes": ("collapse",)}),
        (
            "Timestamps",
            {"fields": ("created_at", "updated_at"), "classes": ("collapse",)},
        ),
    )

    def transaction_id_short(self, obj):
        """Display transaction ID"""
        if obj.transaction:
            return obj.transaction.transaction_id[:15]
        return "-"

    transaction_id_short.short_description = "Transaction"

    def user_email(self, obj):
        """Display user email"""
        if obj.user:
            url = reverse("admin:accounts_user_change", args=[obj.user.id])
            return format_html(
                '<a href="{}" style="font-weight: bold;">{}</a>', url, obj.user.email
            )
        return "No user"

    user_email.short_description = "User"
    user_email.admin_order_field = "user__email"

    def content_short(self, obj):
        """Display truncated content"""
        if obj.content:
            return obj.content[:50] + ("..." if len(obj.content) > 50 else "")
        return "-"

    content_short.short_description = "Content"

    def is_private_display(self, obj):
        """Display private status"""
        if obj.is_private:
            return format_html("🔒 Yes")
        return format_html("🔓 No")

    is_private_display.short_description = "Private"

    def created_at_short(self, obj):
        """Display created at in short format"""
        return obj.created_at.strftime("%Y-%m-%d %H:%M")

    created_at_short.short_description = "Created"

    def get_queryset(self, request):
        """Optimize queryset with select_related"""
        return super().get_queryset(request).select_related("transaction", "user")
