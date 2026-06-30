from django.contrib import admin
from django.utils.html import format_html

from .models import Category, CategoryBudgetHistory, CategoryRule, CategorySummary


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "category_type",
        "icon_display",
        "color_display",
        "user",
        "is_system",
        "is_active",
        "monthly_budget",
    )
    list_filter = ("category_type", "is_system", "is_active", "is_default")
    search_fields = ("name", "description", "user__email")
    readonly_fields = ("created_at", "updated_at", "budget_spent")

    fieldsets = (
        (
            "Basic Information",
            {
                "fields": (
                    "name",
                    "description",
                    "category_type",
                    "icon",
                    "color",
                    "emoji",
                )
            },
        ),
        ("Hierarchy", {"fields": ("parent",)}),
        ("User & System", {"fields": ("user", "is_system", "is_active", "is_default")}),
        (
            "Budget Settings",
            {
                "fields": (
                    "monthly_budget",
                    "weekly_budget",
                    "daily_budget",
                    "budget_frequency",
                    "budget_spent",
                    "budget_period_start",
                    "budget_period_end",
                )
            },
        ),
        ("Notifications", {"fields": ("notify_on_budget_exceed", "budget_threshold")}),
        ("Metadata", {"fields": ("metadata", "created_at", "updated_at")}),
    )

    def icon_display(self, obj):
        return obj.emoji or obj.get_icon_display()

    icon_display.short_description = "Icon"

    def color_display(self, obj):
        return format_html(
            '<span style="display:inline-block;width:20px;height:20px;background-color:{};border-radius:4px;"></span>',
            obj.color,
        )

    color_display.short_description = "Color"

    actions = ["activate_categories", "deactivate_categories"]

    def activate_categories(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f"{updated} categories activated.")

    activate_categories.short_description = "Activate selected categories"

    def deactivate_categories(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f"{updated} categories deactivated.")

    deactivate_categories.short_description = "Deactivate selected categories"


@admin.register(CategoryRule)
class CategoryRuleAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "category",
        "rule_type",
        "match_value",
        "priority",
        "is_active",
    )
    list_filter = ("rule_type", "match_type", "is_active")
    search_fields = ("match_value", "user__email", "category__name")
    readonly_fields = ("created_at", "updated_at")


@admin.register(CategoryBudgetHistory)
class CategoryBudgetHistoryAdmin(admin.ModelAdmin):
    list_display = (
        "category",
        "user",
        "period_start",
        "period_end",
        "budgeted_amount",
        "spent_amount",
    )
    list_filter = ("period_start", "is_completed")
    search_fields = ("category__name", "user__email")
    readonly_fields = ("created_at", "updated_at")


@admin.register(CategorySummary)
class CategorySummaryAdmin(admin.ModelAdmin):
    list_display = (
        "category",
        "user",
        "period_type",
        "period_start",
        "total_transactions",
        "total_spent",
    )
    list_filter = ("period_type", "period_start")
    search_fields = ("category__name", "user__email")
    readonly_fields = ("created_at", "updated_at")
