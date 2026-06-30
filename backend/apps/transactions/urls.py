# apps/transactions/urls.py
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    BudgetAlertViewSet,
    RecurringTransactionViewSet,
    TransactionExportView,
    TransactionStatsView,
    TransactionViewSet,
)

router = DefaultRouter()
router.register(r"transactions", TransactionViewSet, basename="transaction")
router.register(r"recurring", RecurringTransactionViewSet, basename="recurring")
router.register(r"alerts", BudgetAlertViewSet, basename="alert")

urlpatterns = [
    path("", include(router.urls)),
    path("stats/", TransactionStatsView.as_view(), name="transaction-stats"),
    path("export/", TransactionExportView.as_view(), name="transaction-export"),
]
