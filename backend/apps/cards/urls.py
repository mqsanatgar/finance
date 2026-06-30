from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    CardActionView,
    CardDetailView,
    CardFeeView,
    CardListView,
    CardOwnershipCheckView,
    CardRequestViewSet,
    CardStatsView,
    CardTransactionDetailView,
    CardTransactionListView,
    UserCardSummaryView,
)

router = DefaultRouter()
router.register(r"requests", CardRequestViewSet, basename="card-request")

urlpatterns = [
    # Card endpoints
    path("", CardListView.as_view(), name="card-list"),
    path("<int:pk>/", CardDetailView.as_view(), name="card-detail"),
    # Card actions
    path("<int:card_id>/<str:action>/", CardActionView.as_view(), name="card-action"),
    # Card transactions
    path("transactions/", CardTransactionListView.as_view(), name="transaction-list"),
    path(
        "transactions/<int:pk>/",
        CardTransactionDetailView.as_view(),
        name="transaction-detail",
    ),
    # Card fees
    path("<int:card_id>/fees/", CardFeeView.as_view(), name="card-fees"),
    # Card statistics
    path("stats/", CardStatsView.as_view(), name="card-stats"),
    # Card requests
    path("", include(router.urls)),
    path("summary/", UserCardSummaryView.as_view(), name="card-summary"),
    path(
        "<int:card_id>/ownership/",
        CardOwnershipCheckView.as_view(),
        name="card-ownership",
    ),
]
