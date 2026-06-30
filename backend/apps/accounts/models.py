# Import from core
from core.models import BaseModel, SoftDeleteMixin
from core.utils import mask_sensitive_data
from core.validators import validate_phone_number
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class User(AbstractUser, BaseModel, SoftDeleteMixin):
    """
    Custom User model extending Django's AbstractUser with core features
    """

    # Additional fields beyond AbstractUser
    email = models.EmailField(_("email address"), unique=True)
    phone_number = models.CharField(
        max_length=15,
        validators=[validate_phone_number],
        blank=True,
        null=True,
        help_text="Phone number with country code",
    )

    # Profile fields
    avatar = models.ImageField(
        upload_to="avatars/%Y/%m/%d/",
        null=True,
        blank=True,
        help_text="User profile picture",
    )
    date_of_birth = models.DateField(
        null=True, blank=True, help_text="User's date of birth"
    )

    # Address fields
    address_line1 = models.CharField(max_length=255, blank=True)
    address_line2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    postal_code = models.CharField(max_length=20, blank=True)
    country = models.CharField(max_length=100, blank=True)

    # Verification and status
    is_verified = models.BooleanField(
        default=False,
        help_text="Designates whether the user has verified their email/phone",
    )
    is_email_verified = models.BooleanField(default=False)
    is_phone_verified = models.BooleanField(default=False)
    is_kyc_completed = models.BooleanField(default=False)  # Know Your Customer

    # Security tracking
    last_login_ip = models.GenericIPAddressField(null=True, blank=True)
    last_login_location = models.CharField(max_length=255, blank=True)
    login_attempts = models.IntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)

    # Preferences
    preferred_language = models.CharField(
        max_length=10,
        default="en",
        choices=[
            ("en", "English"),
            ("es", "Spanish"),
            ("fr", "French"),
            ("de", "German"),
            ("zh", "Chinese"),
            ("ja", "Japanese"),
        ],
    )
    timezone = models.CharField(
        max_length=50,
        default="UTC",
        choices=[
            ("UTC", "UTC"),
            ("America/New_York", "Eastern Time"),
            ("America/Chicago", "Central Time"),
            ("America/Denver", "Mountain Time"),
            ("America/Los_Angeles", "Pacific Time"),
            ("Europe/London", "London"),
            ("Europe/Paris", "Paris"),
            ("Asia/Dubai", "Dubai"),
            ("Asia/Tokyo", "Tokyo"),
        ],
    )
    notifications_enabled = models.BooleanField(default=True)
    two_factor_enabled = models.BooleanField(default=False)

    # Metadata
    metadata = models.JSONField(default=dict, blank=True)

    # Override username field to use email
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username", "first_name", "last_name"]

    class Meta:
        db_table = "accounts_user"
        verbose_name = _("User")
        verbose_name_plural = _("Users")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["email"]),
            models.Index(fields=["phone_number"]),
            models.Index(fields=["is_verified", "is_active"]),
        ]

    def __str__(self):
        return self.email

    def get_full_name(self):
        """Return the full name of the user"""
        return f"{self.first_name} {self.last_name}".strip()

    def get_short_name(self):
        """Return the short name of the user"""
        return self.first_name

    def get_age(self):
        """Calculate user's age"""
        if self.date_of_birth:
            today = timezone.now().date()
            return (
                today.year
                - self.date_of_birth.year
                - (
                    (today.month, today.day)
                    < (self.date_of_birth.month, self.date_of_birth.day)
                )
            )
        return None

    def get_full_address(self):
        """Return full address as a string"""
        address_parts = [
            self.address_line1,
            self.address_line2,
            self.city,
            self.state,
            self.postal_code,
            self.country,
        ]
        return ", ".join(part for part in address_parts if part)

    def mask_email(self):
        """Return masked email (e.g., j***@example.com)"""
        if "@" in self.email:
            local, domain = self.email.split("@")
            if len(local) > 2:
                masked_local = local[0] + "*" * (len(local) - 2) + local[-1]
            else:
                masked_local = local[0] + "*" * (len(local) - 1)
            return f"{masked_local}@{domain}"
        return self.email

    def mask_phone(self):
        """Return masked phone number (e.g., +1***-**-1234)"""
        if self.phone_number:
            return mask_sensitive_data(self.phone_number, end=-4)
        return None

    def is_fully_verified(self):
        """Check if user is fully verified"""
        return self.is_verified and self.is_email_verified

    def lock_account(self, duration_minutes=30):
        """Lock the user account for specified duration"""
        self.locked_until = timezone.now() + timezone.timedelta(
            minutes=duration_minutes
        )
        self.save(update_fields=["locked_until"])

    def unlock_account(self):
        """Unlock the user account"""
        self.locked_until = None
        self.login_attempts = 0
        self.save(update_fields=["locked_until", "login_attempts"])

    def is_account_locked(self):
        """Check if account is currently locked"""
        if self.locked_until:
            return timezone.now() < self.locked_until
        return False

    def get_active_cards(self):
        """Get all active cards for the user"""
        return self.cards.filter(status="active")

    def get_total_balance(self):
        """Get total available balance across all cards"""
        return self.cards.aggregate(total=models.Sum("available_balance"))["total"] or 0

    def get_total_credit_limit(self):
        """Get total credit limit across all cards"""
        return self.cards.aggregate(total=models.Sum("credit_limit"))["total"] or 0

    def get_recent_transactions(self, limit=10):
        """Get recent transactions for all user's cards"""
        return (
            CardTransaction.objects.filter(user=self)
            .select_related("card")
            .order_by("-transaction_date")[:limit]
        )

    def get_spending_by_category(self, days=30):
        """Get spending breakdown by category for last N days"""
        from datetime import timedelta

        from django.db.models import Sum
        from django.utils import timezone

        start_date = timezone.now() - timedelta(days=days)

        return (
            CardTransaction.objects.filter(
                user=self,
                transaction_type="purchase",
                status="completed",
                transaction_date__gte=start_date,
            )
            .values("merchant_category")
            .annotate(total=Sum("amount"))
            .order_by("-total")
        )

    def get_cards_summary(self):
        """Get a summary of user's cards"""
        cards = self.cards.all()
        return {
            "total_cards": cards.count(),
            "active_cards": cards.filter(status="active").count(),
            "blocked_cards": cards.filter(status="blocked").count(),
            "expired_cards": cards.filter(status="expired").count(),
            "total_balance": self.get_total_balance(),
            "total_credit": self.get_total_credit_limit(),
        }

    def can_request_new_card(self):
        """Check if user can request a new card"""
        # Check if user has any pending requests
        pending_requests = self.card_requests.filter(
            status__in=["pending", "processing"]
        ).exists()

        if pending_requests:
            return False, "You have a pending card request"

        # Check if user has reached maximum cards
        max_cards = 5  # You can make this configurable
        if self.cards.filter(status__in=["active", "pending"]).count() >= max_cards:
            return False, f"You have reached the maximum of {max_cards} cards"

        return True, "You can request a new card"

    def get_default_card(self):
        """Get user's default card (first active card)"""
        return self.cards.filter(status="active").first()

    def get_monthly_spending(self, year=None, month=None):
        """Get spending for a specific month"""
        from datetime import datetime

        from django.db.models import Sum

        if not year or not month:
            now = datetime.now()
            year = now.year
            month = now.month

        return (
            CardTransaction.objects.filter(
                user=self,
                status="completed",
                transaction_type__in=["purchase", "withdrawal"],
                transaction_date__year=year,
                transaction_date__month=month,
            ).aggregate(total=Sum("amount"))["total"]
            or 0
        )


class UserProfile(BaseModel, SoftDeleteMixin):
    """
    Extended user profile with additional information
    """

    USER_TYPES = [
        ("individual", "Individual"),
        ("business", "Business"),
        ("freelancer", "Freelancer"),
        ("student", "Student"),
        ("retired", "Retired"),
    ]

    GENDERS = [
        ("M", "Male"),
        ("F", "Female"),
        ("O", "Other"),
        ("P", "Prefer not to say"),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")

    # Personal information
    user_type = models.CharField(
        max_length=20, choices=USER_TYPES, default="individual"
    )
    gender = models.CharField(max_length=1, choices=GENDERS, blank=True)
    bio = models.TextField(max_length=500, blank=True)
    company = models.CharField(max_length=255, blank=True)
    job_title = models.CharField(max_length=255, blank=True)

    # Social links
    website = models.URLField(blank=True, null=True)
    linkedin = models.URLField(blank=True, null=True)
    twitter = models.URLField(blank=True, null=True)
    github = models.URLField(blank=True, null=True)

    # Preferences
    email_notifications = models.BooleanField(default=True)
    sms_notifications = models.BooleanField(default=False)
    push_notifications = models.BooleanField(default=True)
    newsletter_subscribed = models.BooleanField(default=False)

    # Additional metadata
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "accounts_user_profile"
        verbose_name = _("User Profile")
        verbose_name_plural = _("User Profiles")

    def __str__(self):
        return f"{self.user.email}'s Profile"


class UserActivityLog(BaseModel):
    """
    Track user activities for security and analytics
    """

    ACTION_CHOICES = [
        ("login", "Login"),
        ("login_failed", "Login Failed"),
        ("logout", "Logout"),
        ("register", "Registration"),
        ("password_change", "Password Change"),
        ("password_reset", "Password Reset"),
        ("password_reset_request", "Password Reset Request"),
        ("email_verification", "Email Verification"),
        ("phone_verification", "Phone Verification"),
        ("profile_update", "Profile Update"),
        ("avatar_update", "Avatar Update"),
        ("settings_update", "Settings Update"),
        ("account_lock", "Account Lock"),
        ("account_unlock", "Account Unlock"),
        ("kyc_submission", "KYC Submission"),
        ("kyc_approved", "KYC Approved"),
        ("kyc_rejected", "KYC Rejected"),
        ("two_factor_enable", "2FA Enabled"),
        ("two_factor_disable", "2FA Disabled"),
        ("device_login", "Device Login"),
        ("suspicious_activity", "Suspicious Activity"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="activities")
    action = models.CharField(max_length=30, choices=ACTION_CHOICES)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    location = models.CharField(max_length=255, blank=True)
    device_type = models.CharField(max_length=50, blank=True)
    browser = models.CharField(max_length=100, blank=True)
    os = models.CharField(max_length=100, blank=True)

    # Additional data
    details = models.JSONField(default=dict, blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "accounts_user_activity_log"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "action"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        return f"{self.user.email} - {self.action} at {self.created_at}"


class UserDevice(BaseModel):
    """
    Track user devices for security
    """

    DEVICE_TYPES = [
        ("desktop", "Desktop"),
        ("mobile", "Mobile"),
        ("tablet", "Tablet"),
        ("other", "Other"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="devices")
    device_id = models.CharField(max_length=255, unique=True)
    device_type = models.CharField(max_length=20, choices=DEVICE_TYPES)
    device_name = models.CharField(max_length=255)
    browser = models.CharField(max_length=100)
    os = models.CharField(max_length=100)
    ip_address = models.GenericIPAddressField()
    last_active = models.DateTimeField(auto_now=True)
    is_trusted = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "accounts_user_device"
        ordering = ["-last_active"]
        unique_together = [["user", "device_id"]]

    def __str__(self):
        return f"{self.user.email} - {self.device_name}"


class UserSession(BaseModel):
    """
    Track active user sessions
    """

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="sessions")
    session_key = models.CharField(max_length=255, unique=True, db_index=True)
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField()
    expires_at = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "accounts_user_session"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user.email} - {self.session_key[:20]}"

    def is_expired(self):
        """Check if session has expired"""
        return timezone.now() > self.expires_at


class PasswordResetToken(BaseModel):
    """
    Manage password reset tokens
    """

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="password_reset_tokens"
    )
    token = models.CharField(max_length=255, unique=True, db_index=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "accounts_password_reset_token"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user.email} - {self.token[:20]}"

    def is_valid(self):
        """Check if token is still valid"""
        return not self.is_used and timezone.now() < self.expires_at


class EmailVerificationToken(BaseModel):
    """
    Manage email verification tokens
    """

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="email_verification_tokens"
    )
    token = models.CharField(max_length=255, unique=True, db_index=True)
    email = models.EmailField()  # The email being verified
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)

    class Meta:
        db_table = "accounts_email_verification_token"

    def __str__(self):
        return f"{self.user.email} - {self.token[:20]}"

    def is_valid(self):
        """Check if token is still valid"""
        return not self.is_used and timezone.now() < self.expires_at
