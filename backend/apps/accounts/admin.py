from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.translation import gettext_lazy as _

from .models import (
    EmailVerificationToken,
    PasswordResetToken,
    User,
    UserActivityLog,
    UserDevice,
    UserProfile,
    UserSession,
)


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    """
    Custom admin for User model
    """

    list_display = (
        "email",
        "username",
        "first_name",
        "last_name",
        "is_verified",
        "is_active",
        "is_staff",
        "created_at",
    )
    list_filter = ("is_verified", "is_active", "is_staff", "is_superuser")
    search_fields = ("email", "username", "first_name", "last_name", "phone_number")
    ordering = ("-created_at",)

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        (
            _("Personal info"),
            {
                "fields": (
                    "username",
                    "first_name",
                    "last_name",
                    "phone_number",
                    "date_of_birth",
                    "avatar",
                )
            },
        ),
        (
            _("Address"),
            {
                "fields": (
                    "address_line1",
                    "address_line2",
                    "city",
                    "state",
                    "postal_code",
                    "country",
                )
            },
        ),
        (
            _("Verification"),
            {
                "fields": (
                    "is_verified",
                    "is_email_verified",
                    "is_phone_verified",
                    "is_kyc_completed",
                )
            },
        ),
        (
            _("Security"),
            {
                "fields": (
                    "last_login_ip",
                    "last_login_location",
                    "login_attempts",
                    "locked_until",
                )
            },
        ),
        (
            _("Preferences"),
            {
                "fields": (
                    "preferred_language",
                    "timezone",
                    "notifications_enabled",
                    "two_factor_enabled",
                )
            },
        ),
        (
            _("Permissions"),
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                ),
            },
        ),
        (_("Important dates"), {"fields": ("last_login", "created_at", "updated_at")}),
        (_("Metadata"), {"fields": ("metadata",)}),
    )

    readonly_fields = ("last_login", "created_at", "updated_at")

    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "username", "password1", "password2"),
            },
        ),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("profile")


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    """
    Admin for UserProfile
    """

    list_display = ("user", "user_type", "gender", "company", "job_title")
    list_filter = ("user_type", "gender", "email_notifications")
    search_fields = ("user__email", "user__username", "company", "bio")
    readonly_fields = ("created_at", "updated_at")


@admin.register(UserActivityLog)
class UserActivityLogAdmin(admin.ModelAdmin):
    """
    Admin for UserActivityLog
    """

    list_display = ("user", "action", "ip_address", "created_at")
    list_filter = ("action", "created_at")
    search_fields = ("user__email", "user__username", "ip_address")
    readonly_fields = ("created_at",)


@admin.register(UserDevice)
class UserDeviceAdmin(admin.ModelAdmin):
    """
    Admin for UserDevice
    """

    list_display = ("user", "device_name", "device_type", "is_trusted", "last_active")
    list_filter = ("device_type", "is_trusted", "is_active")
    search_fields = ("user__email", "device_name", "device_id")
    readonly_fields = ("created_at", "updated_at")


@admin.register(UserSession)
class UserSessionAdmin(admin.ModelAdmin):
    """
    Admin for UserSession
    """

    list_display = ("user", "session_key", "ip_address", "expires_at", "is_active")
    list_filter = ("is_active", "created_at")
    search_fields = ("user__email", "session_key", "ip_address")
    readonly_fields = ("created_at", "updated_at")


@admin.register(PasswordResetToken)
class PasswordResetTokenAdmin(admin.ModelAdmin):
    """
    Admin for PasswordResetToken
    """

    list_display = ("user", "token", "expires_at", "is_used")
    list_filter = ("is_used", "created_at")
    search_fields = ("user__email", "token")
    readonly_fields = ("created_at",)


@admin.register(EmailVerificationToken)
class EmailVerificationTokenAdmin(admin.ModelAdmin):
    """
    Admin for EmailVerificationToken
    """

    list_display = ("user", "email", "expires_at", "is_used")
    list_filter = ("is_used", "created_at")
    search_fields = ("user__email", "email", "token")
    readonly_fields = ("created_at",)
