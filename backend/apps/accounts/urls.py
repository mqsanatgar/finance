from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    ChangePasswordView,
    LoginView,
    LogoutView,
    PasswordResetConfirmView,
    PasswordResetRequestView,
    RegisterView,
    ResendVerificationView,
    UserActivityLogView,
    UserDeleteView,
    UserDetailView,
    UserDeviceViewSet,
    UserProfileView,
    VerifyEmailView,
)

router = DefaultRouter()
router.register(r"devices", UserDeviceViewSet, basename="device")

urlpatterns = [
    # Authentication
    path("register/", RegisterView.as_view(), name="register"),
    path("login/", LoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    # Profile
    path("profile/", UserProfileView.as_view(), name="profile"),
    path("me/", UserDetailView.as_view(), name="user-detail"),
    path("delete/", UserDeleteView.as_view(), name="user-delete"),
    # Password management
    path("change-password/", ChangePasswordView.as_view(), name="change-password"),
    path("password-reset/", PasswordResetRequestView.as_view(), name="password-reset"),
    path(
        "password-reset/confirm/",
        PasswordResetConfirmView.as_view(),
        name="password-reset-confirm",
    ),
    # Email verification
    path("verify-email/", VerifyEmailView.as_view(), name="verify-email"),
    path(
        "resend-verification/",
        ResendVerificationView.as_view(),
        name="resend-verification",
    ),
    # Activity logs
    path("activities/", UserActivityLogView.as_view(), name="activities"),
    # Device management
    path("", include(router.urls)),
]
