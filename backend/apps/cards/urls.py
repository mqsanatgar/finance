# apps/cards/urls.py
from django.urls import path

from .views import (
    CardActionView,
    CardDetailView,
    CardListView,
    CardStatsView,
    CardTransactionDetailView,
    CardTransactionListView,
)

# If you have a viewset for card requests
# from .views import CardRequestViewSet

# router = DefaultRouter()
# router.register(r'requests', CardRequestViewSet, basename='card-request')

urlpatterns = [
    # Card endpoints
    path("", CardListView.as_view(), name="card-list"),
    path("<int:pk>/", CardDetailView.as_view(), name="card-detail"),
    # Card actions (lock, unlock, activate, deactivate)
    path("<int:card_id>/<str:action>/", CardActionView.as_view(), name="card-action"),
    # Card transactions
    path("transactions/", CardTransactionListView.as_view(), name="transaction-list"),
    path(
        "transactions/<int:pk>/",
        CardTransactionDetailView.as_view(),
        name="transaction-detail",
    ),
    # Card statistics
    path("stats/", CardStatsView.as_view(), name="card-stats"),
    # Include router URLs if using viewset
    # path('', include(router.urls)),
]
