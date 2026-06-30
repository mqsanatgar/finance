import random
import string

from django.conf import settings
from django.contrib.auth import get_user_model, update_session_auth_hash
from django.core.mail import send_mail
from django.utils import timezone
from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import User, UserActivityLog, UserDevice
from .serializers import (
    ChangePasswordSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    UserActivityLogSerializer,
    UserDetailedSerializer,
    UserDeviceSerializer,
    UserLoginSerializer,
    UserProfileSerializer,
    UserRegisterSerializer,
    UserUpdateSerializer,
)

User = get_user_model()


class RegisterView(generics.CreateAPIView):
    """
    Register a new user
    """

    queryset = User.objects.all()
    permission_classes = [permissions.AllowAny]
    serializer_class = UserRegisterSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context.update(
            {
                "ip_address": self.request.META.get("REMOTE_ADDR"),
                "user_agent": self.request.META.get("HTTP_USER_AGENT"),
            }
        )
        return context


class LoginView(APIView):
    """
    Login user and return JWT tokens
    """

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = UserLoginSerializer(
            data=request.data,
            context={
                "ip_address": request.META.get("REMOTE_ADDR"),
                "user_agent": request.META.get("HTTP_USER_AGENT"),
            },
        )
        serializer.is_valid(raise_exception=True)
        return Response(serializer.validated_data)


class LogoutView(APIView):
    """
    Logout user
    """

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        # Log the logout activity
        UserActivityLog.objects.create(
            user=request.user,
            action="logout",
            ip_address=request.META.get("REMOTE_ADDR"),
            user_agent=request.META.get("HTTP_USER_AGENT"),
        )

        # Blacklist the refresh token
        try:
            refresh_token = request.data.get("refresh")
            from rest_framework_simplejwt.tokens import RefreshToken

            token = RefreshToken(refresh_token)
            token.blacklist()
        except Exception:
            pass

        return Response({"message": "Successfully logged out."})


class UserProfileView(generics.RetrieveUpdateAPIView):
    """
    View and update user profile
    """

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = UserProfileSerializer

    def get_object(self):
        return self.request.user.profile


class UserDetailView(generics.RetrieveUpdateAPIView):
    """
    View and update user details
    """

    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method == "GET":
            return UserDetailedSerializer
        return UserUpdateSerializer

    def get_object(self):
        return self.request.user

    def perform_update(self, serializer):
        serializer.save()
        # Log profile update
        UserActivityLog.objects.create(
            user=self.request.user,
            action="profile_update",
            ip_address=self.request.META.get("REMOTE_ADDR"),
            user_agent=self.request.META.get("HTTP_USER_AGENT"),
        )


class ChangePasswordView(APIView):
    """
    Change user password
    """

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = request.user
        if not user.check_password(serializer.validated_data["old_password"]):
            return Response(
                {"old_password": "Wrong password."}, status=status.HTTP_400_BAD_REQUEST
            )

        user.set_password(serializer.validated_data["new_password"])
        user.save()
        update_session_auth_hash(request, user)

        # Log password change
        UserActivityLog.objects.create(
            user=user,
            action="password_change",
            ip_address=request.META.get("REMOTE_ADDR"),
            user_agent=request.META.get("HTTP_USER_AGENT"),
        )

        return Response({"message": "Password changed successfully."})


class PasswordResetRequestView(APIView):
    """
    Request password reset
    """

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]
        user = User.objects.get(email=email)

        # Generate reset token
        token = "".join(random.choices(string.ascii_letters + string.digits, k=40))
        expires_at = timezone.now() + timezone.timedelta(hours=24)

        # Save token (you should have a model for this)
        # For simplicity, we'll just send email
        # In production, use a proper token model

        # Send reset email
        reset_link = f"{settings.FRONTEND_URL}/reset-password?token={token}"
        send_mail(
            subject="Password Reset Request",
            message=f"Click the following link to reset your password: {reset_link}",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            fail_silently=False,
        )

        # Log password reset request
        UserActivityLog.objects.create(
            user=user,
            action="password_reset_request",
            ip_address=request.META.get("REMOTE_ADDR"),
            user_agent=request.META.get("HTTP_USER_AGENT"),
        )

        return Response({"message": "Password reset email sent."})


class PasswordResetConfirmView(APIView):
    """
    Confirm password reset
    """

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        token = serializer.validated_data["token"]
        # In production, validate token from database
        # For now, assume token is valid

        # In production, get user from token
        # user = get_user_from_token(token)
        # user.set_password(serializer.validated_data['new_password'])
        # user.save()

        # Log password reset
        # UserActivityLog.objects.create(
        #     user=user,
        #     action='password_reset',
        #     ip_address=request.META.get('REMOTE_ADDR'),
        #     user_agent=request.META.get('HTTP_USER_AGENT'),
        # )

        return Response({"message": "Password reset successful."})


class UserActivityLogView(generics.ListAPIView):
    """
    View user activity logs
    """

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = UserActivityLogSerializer

    def get_queryset(self):
        return UserActivityLog.objects.filter(user=self.request.user)


class UserDeviceViewSet(viewsets.ModelViewSet):
    """
    Manage user devices
    """

    serializer_class = UserDeviceSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return UserDevice.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=True, methods=["post"])
    def toggle_trust(self, request, pk=None):
        """
        Toggle device trust status
        """
        device = self.get_object()
        device.is_trusted = not device.is_trusted
        device.save()
        return Response({"status": "updated"})


class VerifyEmailView(APIView):
    """
    Verify user email
    """

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        # In production, validate token and verify email
        # For now, just return success
        return Response({"message": "Email verified successfully."})


class ResendVerificationView(APIView):
    """
    Resend verification email
    """

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        user = request.user
        # Send verification email
        # ...
        return Response({"message": "Verification email sent."})


class UserDeleteView(APIView):
    """
    Delete user account (soft delete)
    """

    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request):
        user = request.user
        user.is_active = False
        user.is_deleted = True
        user.deleted_at = timezone.now()
        user.save()

        # Log account deletion
        UserActivityLog.objects.create(
            user=user,
            action="profile_update",
            ip_address=request.META.get("REMOTE_ADDR"),
            user_agent=request.META.get("HTTP_USER_AGENT"),
            details={"action": "account_deleted"},
        )

        return Response({"message": "Account deleted successfully."})
