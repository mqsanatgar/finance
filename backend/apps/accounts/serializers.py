
from apps.core.validators import validate_phone_number
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.utils import timezone
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from .models import (
    User,
    UserActivityLog,
    UserDevice,
    UserProfile,
)

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """Basic user serializer"""

    full_name = serializers.SerializerMethodField()
    age = serializers.SerializerMethodField()
    full_address = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "username",
            "first_name",
            "last_name",
            "full_name",
            "phone_number",
            "avatar",
            "date_of_birth",
            "age",
            "address_line1",
            "address_line2",
            "city",
            "state",
            "postal_code",
            "country",
            "full_address",
            "is_verified",
            "is_email_verified",
            "is_phone_verified",
            "is_kyc_completed",
            "preferred_language",
            "timezone",
            "notifications_enabled",
            "two_factor_enabled",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "is_verified",
            "is_email_verified",
            "is_phone_verified",
            "is_kyc_completed",
            "created_at",
            "updated_at",
        )

    def get_full_name(self, obj):
        return obj.get_full_name()

    def get_age(self, obj):
        return obj.get_age()

    def get_full_address(self, obj):
        return obj.get_full_address()


class UserProfileSerializer(serializers.ModelSerializer):
    """User profile serializer"""

    user = UserSerializer(read_only=True)

    class Meta:
        model = UserProfile
        fields = (
            "id",
            "user",
            "user_type",
            "gender",
            "bio",
            "company",
            "job_title",
            "website",
            "linkedin",
            "twitter",
            "github",
            "email_notifications",
            "sms_notifications",
            "push_notifications",
            "newsletter_subscribed",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "user", "created_at", "updated_at")


class UserDetailedSerializer(UserSerializer):
    """Detailed user serializer with profile"""

    profile = UserProfileSerializer(read_only=True)

    class Meta(UserSerializer.Meta):
        fields = UserSerializer.Meta.fields + ("profile",)


class UserRegisterSerializer(serializers.ModelSerializer):
    """Serializer for user registration"""

    password = serializers.CharField(
        write_only=True, required=True, validators=[validate_password]
    )
    password2 = serializers.CharField(write_only=True, required=True)
    accept_terms = serializers.BooleanField(write_only=True, required=True)

    class Meta:
        model = User
        fields = (
            "email",
            "username",
            "password",
            "password2",
            "first_name",
            "last_name",
            "phone_number",
            "date_of_birth",
            "accept_terms",
        )

    def validate(self, attrs):
        # Check password match
        if attrs["password"] != attrs["password2"]:
            raise serializers.ValidationError(
                {"password": "Password fields didn't match."}
            )

        # Check terms acceptance
        if not attrs.get("accept_terms"):
            raise serializers.ValidationError(
                {"accept_terms": "You must accept the terms and conditions."}
            )

        # Validate phone number if provided
        if attrs.get("phone_number"):
            try:
                validate_phone_number(attrs["phone_number"])
            except ValidationError as e:
                raise serializers.ValidationError({"phone_number": str(e)})

        return attrs

    def create(self, validated_data):
        # Remove fields not needed for user creation
        validated_data.pop("password2")
        validated_data.pop("accept_terms")

        # Create user
        user = User.objects.create_user(**validated_data)

        # Create user profile
        UserProfile.objects.create(user=user)

        # Log registration activity
        UserActivityLog.objects.create(
            user=user,
            action="register",
            ip_address=self.context.get("ip_address"),
            user_agent=self.context.get("user_agent"),
        )

        return user


class UserLoginSerializer(serializers.Serializer):
    """Serializer for user login"""

    email = serializers.EmailField(required=True)
    password = serializers.CharField(required=True, write_only=True)

    def validate(self, attrs):
        email = attrs.get("email")
        password = attrs.get("password")

        # Check if user exists
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            raise serializers.ValidationError(
                {"email": "No user found with this email address."}
            )

        # Check if account is locked
        if user.is_account_locked():
            raise serializers.ValidationError(
                {"account": f"Your account is locked until {user.locked_until}"}
            )

        # Authenticate user
        user = authenticate(email=email, password=password)

        if not user:
            # Increment login attempts
            user.login_attempts += 1
            if user.login_attempts >= 5:
                user.lock_account()
            user.save(update_fields=["login_attempts", "locked_until"])

            # Log failed login
            UserActivityLog.objects.create(
                user=user,
                action="login_failed",
                ip_address=self.context.get("ip_address"),
                user_agent=self.context.get("user_agent"),
                details={"attempts": user.login_attempts},
            )

            raise serializers.ValidationError({"password": "Invalid credentials."})

        # Reset login attempts on successful login
        user.login_attempts = 0
        user.last_login = timezone.now()
        user.last_login_ip = self.context.get("ip_address")
        user.save(update_fields=["login_attempts", "last_login", "last_login_ip"])

        # Log successful login
        UserActivityLog.objects.create(
            user=user,
            action="login",
            ip_address=self.context.get("ip_address"),
            user_agent=self.context.get("user_agent"),
        )

        # Generate tokens
        refresh = RefreshToken.for_user(user)

        return {
            "user": UserSerializer(user).data,
            "refresh": str(refresh),
            "access": str(refresh.access_token),
        }


class UserUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating user details"""

    class Meta:
        model = User
        fields = (
            "first_name",
            "last_name",
            "phone_number",
            "avatar",
            "date_of_birth",
            "address_line1",
            "address_line2",
            "city",
            "state",
            "postal_code",
            "country",
            "preferred_language",
            "timezone",
            "notifications_enabled",
        )

    def validate_phone_number(self, value):
        if value:
            try:
                validate_phone_number(value)
            except ValidationError as e:
                raise serializers.ValidationError(str(e))
        return value


class ChangePasswordSerializer(serializers.Serializer):
    """Serializer for changing password"""

    old_password = serializers.CharField(required=True, write_only=True)
    new_password = serializers.CharField(
        required=True, write_only=True, validators=[validate_password]
    )
    new_password2 = serializers.CharField(required=True, write_only=True)

    def validate(self, attrs):
        if attrs["new_password"] != attrs["new_password2"]:
            raise serializers.ValidationError(
                {"new_password": "Password fields didn't match."}
            )
        return attrs


class PasswordResetRequestSerializer(serializers.Serializer):
    """Serializer for requesting password reset"""

    email = serializers.EmailField(required=True)

    def validate_email(self, value):
        try:
            user = User.objects.get(email=value)
        except User.DoesNotExist:
            raise serializers.ValidationError("No user found with this email address.")
        return value


class PasswordResetConfirmSerializer(serializers.Serializer):
    """Serializer for confirming password reset"""

    token = serializers.CharField(required=True)
    new_password = serializers.CharField(
        required=True, write_only=True, validators=[validate_password]
    )
    new_password2 = serializers.CharField(required=True, write_only=True)

    def validate(self, attrs):
        if attrs["new_password"] != attrs["new_password2"]:
            raise serializers.ValidationError(
                {"new_password": "Password fields didn't match."}
            )
        return attrs


class UserActivityLogSerializer(serializers.ModelSerializer):
    """Serializer for user activity logs"""

    user = UserSerializer(read_only=True)

    class Meta:
        model = UserActivityLog
        fields = "__all__"
        read_only_fields = ("id", "user", "created_at")


class UserDeviceSerializer(serializers.ModelSerializer):
    """Serializer for user devices"""

    class Meta:
        model = UserDevice
        fields = "__all__"
        read_only_fields = ("id", "user", "created_at", "updated_at")
