# apps/transactions/views.py
import csv
import logging
from datetime import timedelta
from decimal import Decimal

from django.db.models import Count, Q, Sum
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    BudgetAlert,
    RecurringTransaction,
    Transaction,
)
from .serializers import (
    BudgetAlertSerializer,
    RecurringTransactionCreateSerializer,
    RecurringTransactionSerializer,
    TransactionCreateSerializer,
    TransactionNoteCreateSerializer,
    TransactionSerializer,
    TransactionSplitCreateSerializer,
    TransactionSplitSerializer,
    TransactionUpdateSerializer,
)

logger = logging.getLogger(__name__)


class TransactionViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Transactions
    """

    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.action == "create":
            return TransactionCreateSerializer
        elif self.action in ["update", "partial_update"]:
            return TransactionUpdateSerializer
        return TransactionSerializer

    def get_queryset(self):
        queryset = Transaction.objects.filter(user=self.request.user)

        # Filter by transaction type
        transaction_type = self.request.query_params.get("type")
        if transaction_type:
            queryset = queryset.filter(transaction_type=transaction_type)

        # Filter by status
        status = self.request.query_params.get("status")
        if status:
            queryset = queryset.filter(status=status)

        # Filter by category
        category = self.request.query_params.get("category")
        if category:
            queryset = queryset.filter(category_id=category)

        # Filter by card
        card = self.request.query_params.get("card")
        if card:
            queryset = queryset.filter(card_id=card)

        # Filter by date range
        start_date = self.request.query_params.get("start_date")
        end_date = self.request.query_params.get("end_date")
        if start_date:
            queryset = queryset.filter(transaction_date__gte=start_date)
        if end_date:
            queryset = queryset.filter(transaction_date__lte=end_date)

        # Filter by amount range
        min_amount = self.request.query_params.get("min_amount")
        max_amount = self.request.query_params.get("max_amount")
        if min_amount:
            queryset = queryset.filter(amount__gte=min_amount)
        if max_amount:
            queryset = queryset.filter(amount__lte=max_amount)

        # Search by description or merchant
        search = self.request.query_params.get("search")
        if search:
            queryset = queryset.filter(
                Q(description__icontains=search)
                | Q(merchant_name__icontains=search)
                | Q(notes__icontains=search)
            )

        return queryset.select_related("user", "card", "category")

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
        self._check_budget_alerts(serializer.instance)

    def _check_budget_alerts(self, transaction):
        """Check if transaction triggers any budget alerts"""
        if not transaction.category or not transaction.category.monthly_budget:
            return

        # Get current month spending
        from django.db.models import Sum

        start_of_month = timezone.now().replace(
            day=1, hour=0, minute=0, second=0, microsecond=0
        )
        total_spent = Transaction.objects.filter(
            user=self.request.user,
            category=transaction.category,
            transaction_type="expense",
            status="completed",
            transaction_date__gte=start_of_month,
        ).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")

        budget = transaction.category.monthly_budget
        percentage = (total_spent / budget) * 100

        # Check for budget exceeded
        if total_spent > budget:
            BudgetAlert.objects.create(
                user=self.request.user,
                category=transaction.category,
                alert_type="budget_exceeded",
                message=f"Budget exceeded for {transaction.category.name}: ${total_spent} of ${budget} spent",
                data={
                    "total_spent": float(total_spent),
                    "budget": float(budget),
                    "percentage": float(percentage),
                },
            )
        # Check for warning threshold (80%)
        elif percentage >= 80:
            BudgetAlert.objects.create(
                user=self.request.user,
                category=transaction.category,
                alert_type="budget_warning",
                message=f"Budget warning for {transaction.category.name}: {percentage:.1f}% of budget used",
                data={
                    "total_spent": float(total_spent),
                    "budget": float(budget),
                    "percentage": float(percentage),
                },
            )

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        """Cancel a transaction"""
        transaction = self.get_object()
        transaction.cancel()
        return Response(
            {
                "message": "Transaction cancelled successfully",
                "status": transaction.status,
            }
        )

    @action(detail=True, methods=["post"])
    def refund(self, request, pk=None):
        """Refund a transaction"""
        transaction = self.get_object()
        refund = transaction.refund()
        if refund:
            return Response(
                {
                    "message": "Transaction refunded successfully",
                    "refund_id": refund.transaction_id,
                    "refund_amount": refund.amount,
                }
            )
        return Response(
            {"error": "Transaction cannot be refunded"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    @action(detail=True, methods=["post"])
    def add_note(self, request, pk=None):
        """Add a note to a transaction"""
        transaction = self.get_object()
        serializer = TransactionNoteCreateSerializer(
            data=request.data, context={"request": request, "transaction": transaction}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def add_split(self, request, pk=None):
        """Add a split to a transaction"""
        transaction = self.get_object()
        serializer = TransactionSplitCreateSerializer(
            data=request.data, context={"request": request, "transaction": transaction}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save(transaction=transaction)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def splits(self, request, pk=None):
        """Get all splits for a transaction"""
        transaction = self.get_object()
        splits = transaction.splits.all()
        serializer = TransactionSplitSerializer(splits, many=True)
        return Response(serializer.data)


class TransactionStatsView(APIView):
    """
    Get transaction statistics
    """

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user

        # Get date range
        days = int(request.query_params.get("days", 30))
        start_date = timezone.now() - timedelta(days=days)

        # Get all transactions
        transactions = Transaction.objects.filter(
            user=user, status="completed", transaction_date__gte=start_date
        )

        # Basic stats
        total_income = transactions.filter(transaction_type="income").aggregate(
            total=Sum("amount")
        )["total"] or Decimal("0.00")

        total_expense = transactions.filter(transaction_type="expense").aggregate(
            total=Sum("amount")
        )["total"] or Decimal("0.00")

        total_transfers = transactions.filter(transaction_type="transfer").aggregate(
            total=Sum("amount")
        )["total"] or Decimal("0.00")

        total_savings = transactions.filter(transaction_type="savings").aggregate(
            total=Sum("amount")
        )["total"] or Decimal("0.00")

        net_savings = total_income - total_expense

        # Spending by category
        spending_by_category = (
            transactions.filter(transaction_type="expense")
            .values("category__name")
            .annotate(total=Sum("amount"), count=Count("id"))
            .order_by("-total")
        )

        # Income by category
        income_by_category = (
            transactions.filter(transaction_type="income")
            .values("category__name")
            .annotate(total=Sum("amount"), count=Count("id"))
            .order_by("-total")
        )

        # Monthly trends
        monthly_data = []
        for i in range(6):
            month_start = start_date.replace(day=1) + timedelta(days=30 * i)
            month_end = month_start + timedelta(days=30)
            month_transactions = transactions.filter(
                transaction_date__gte=month_start, transaction_date__lte=month_end
            )
            monthly_data.append(
                {
                    "month": month_start.strftime("%Y-%m"),
                    "income": month_transactions.filter(
                        transaction_type="income"
                    ).aggregate(total=Sum("amount"))["total"]
                    or Decimal("0.00"),
                    "expense": month_transactions.filter(
                        transaction_type="expense"
                    ).aggregate(total=Sum("amount"))["total"]
                    or Decimal("0.00"),
                    "savings": month_transactions.filter(
                        transaction_type="savings"
                    ).aggregate(total=Sum("amount"))["total"]
                    or Decimal("0.00"),
                    "count": month_transactions.count(),
                }
            )

        return Response(
            {
                "period": {
                    "days": days,
                    "start_date": start_date,
                    "end_date": timezone.now(),
                },
                "summary": {
                    "total_income": total_income,
                    "total_expense": total_expense,
                    "total_transfers": total_transfers,
                    "total_savings": total_savings,
                    "net_savings": net_savings,
                    "transaction_count": transactions.count(),
                },
                "spending_by_category": spending_by_category,
                "income_by_category": income_by_category,
                "monthly_trends": monthly_data,
            }
        )


class TransactionExportView(APIView):
    """
    Export transactions as CSV
    """

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user

        # Get date range
        start_date = request.query_params.get("start_date")
        end_date = request.query_params.get("end_date")

        transactions = Transaction.objects.filter(user=user)

        if start_date:
            transactions = transactions.filter(transaction_date__gte=start_date)
        if end_date:
            transactions = transactions.filter(transaction_date__lte=end_date)

        # Create CSV
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = (
            f'attachment; filename="transactions_{timezone.now().strftime("%Y%m%d")}.csv"'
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
                "Location",
                "Reference",
            ]
        )

        for transaction in transactions:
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
                    transaction.description,
                    transaction.get_status_display(),
                    transaction.location,
                    transaction.reference_number,
                ]
            )

        return response


class RecurringTransactionViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Recurring Transactions
    """

    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.action == "create":
            return RecurringTransactionCreateSerializer
        return RecurringTransactionSerializer

    def get_queryset(self):
        return RecurringTransaction.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=True, methods=["post"])
    def toggle_active(self, request, pk=None):
        """Toggle recurring transaction active status"""
        recurring = self.get_object()
        recurring.is_active = not recurring.is_active
        recurring.save()
        return Response(
            {
                "message": f"Recurring transaction {'activated' if recurring.is_active else 'deactivated'}",
                "is_active": recurring.is_active,
            }
        )

    @action(detail=True, methods=["post"])
    def process_now(self, request, pk=None):
        """Process recurring transaction immediately"""
        recurring = self.get_object()
        transaction = recurring.process()
        if transaction:
            return Response(
                {
                    "message": "Recurring transaction processed successfully",
                    "transaction_id": transaction.transaction_id,
                }
            )
        return Response(
            {"error": "Transaction could not be processed"},
            status=status.HTTP_400_BAD_REQUEST,
        )


class BudgetAlertViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for Budget Alerts
    """

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = BudgetAlertSerializer

    def get_queryset(self):
        return BudgetAlert.objects.filter(
            user=self.request.user, is_dismissed=False
        ).order_by("-sent_at")

    @action(detail=True, methods=["post"])
    def dismiss(self, request, pk=None):
        """Dismiss a budget alert"""
        alert = self.get_object()
        alert.is_dismissed = True
        alert.save()
        return Response({"message": "Alert dismissed"})

    @action(detail=False, methods=["post"])
    def dismiss_all(self, request):
        """Dismiss all budget alerts"""
        alerts = BudgetAlert.objects.filter(user=request.user, is_dismissed=False)
        count = alerts.update(is_dismissed=True)
        return Response({"message": f"{count} alerts dismissed"})
