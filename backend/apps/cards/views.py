import logging
from datetime import timedelta

from core.permissions import IsOwnerOrAdmin
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Card, CardFee, CardRequest, CardStatus, CardTransaction
from .serializers import (
    CardCreateSerializer,
    CardFeeSerializer,
    CardRequestCreateSerializer,
    CardRequestSerializer,
    CardSerializer,
    CardTransactionCreateSerializer,
    CardTransactionSerializer,
)

logger = logging.getLogger(__name__)


class CardListView(generics.ListCreateAPIView):
    """
    List user's cards or create a new card
    """

    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return CardCreateSerializer
        return CardSerializer

    def get_queryset(self):
        return Card.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class CardDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a card
    """

    permission_classes = [permissions.IsAuthenticated, IsOwnerOrAdmin]
    serializer_class = CardSerializer

    def get_queryset(self):
        return Card.objects.filter(user=self.request.user)

    def perform_destroy(self, instance):
        instance.status = CardStatus.CLOSED
        instance.is_active = False
        instance.save()


class CardTransactionListView(generics.ListCreateAPIView):
    """
    List card transactions or create a new transaction
    """

    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return CardTransactionCreateSerializer
        return CardTransactionSerializer

    def get_queryset(self):
        # Show transactions for user's cards only
        user_cards = Card.objects.filter(user=self.request.user)
        return CardTransaction.objects.filter(card__in=user_cards).select_related(
            "card", "user"
        )

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class CardTransactionDetailView(generics.RetrieveAPIView):
    """
    Retrieve a specific transaction
    """

    permission_classes = [permissions.IsAuthenticated, IsOwnerOrAdmin]
    serializer_class = CardTransactionSerializer

    def get_queryset(self):
        user_cards = Card.objects.filter(user=self.request.user)
        return CardTransaction.objects.filter(card__in=user_cards)


class CardRequestViewSet(viewsets.ModelViewSet):
    """
    ViewSet for card requests
    """

    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.action == "create":
            return CardRequestCreateSerializer
        return CardRequestSerializer

    def get_queryset(self):
        return CardRequest.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        """Cancel a pending card request"""
        request_obj = self.get_object()

        if request_obj.status not in ["pending", "processing"]:
            return Response(
                {"error": "Only pending or processing requests can be cancelled"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        request_obj.status = "cancelled"
        request_obj.save()

        return Response({"message": "Request cancelled successfully"})

    @action(detail=True, methods=["get"])
    def status(self, request, pk=None):
        """Get request status"""
        request_obj = self.get_object()
        return Response(
            {
                "status": request_obj.status,
                "status_display": request_obj.get_status_display(),
                "created_at": request_obj.created_at,
                "updated_at": request_obj.updated_at,
            }
        )


class CardActionView(APIView):
    """
    Perform actions on a card (lock, unlock, etc.)
    """

    permission_classes = [permissions.IsAuthenticated, IsOwnerOrAdmin]

    def post(self, request, card_id, action):
        card = get_object_or_404(Card, id=card_id, user=request.user)

        if action == "lock":
            duration = request.data.get("duration_minutes", 30)
            card.lock_card(duration_minutes=duration)
            return Response(
                {
                    "message": f"Card locked for {duration} minutes",
                    "status": card.status,
                    "locked_until": card.locked_until,
                }
            )

        elif action == "unlock":
            card.unlock_card()
            return Response(
                {"message": "Card unlocked successfully", "status": card.status}
            )

        elif action == "activate":
            card.status = CardStatus.ACTIVE
            card.save()
            return Response(
                {"message": "Card activated successfully", "status": card.status}
            )

        elif action == "deactivate":
            card.status = CardStatus.INACTIVE
            card.save()
            return Response(
                {"message": "Card deactivated successfully", "status": card.status}
            )

        elif action == "report_lost":
            card.status = CardStatus.LOST
            card.save()
            return Response(
                {
                    "message": "Card reported as lost. Please request a replacement.",
                    "status": card.status,
                }
            )

        elif action == "report_stolen":
            card.status = CardStatus.STOLEN
            card.save()
            return Response(
                {
                    "message": "Card reported as stolen. Please request a replacement.",
                    "status": card.status,
                }
            )

        else:
            return Response(
                {"error": f"Invalid action: {action}"},
                status=status.HTTP_400_BAD_REQUEST,
            )


class CardStatsView(APIView):
    """
    Get card statistics
    """

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        cards = Card.objects.filter(user=user)

        # Basic stats
        total_cards = cards.count()
        active_cards = cards.filter(status=CardStatus.ACTIVE).count()

        # Spending stats (last 30 days)
        thirty_days_ago = timezone.now() - timedelta(days=30)
        transactions = CardTransaction.objects.filter(
            card__in=cards, status="completed", transaction_date__gte=thirty_days_ago
        )

        total_spent = (
            transactions.filter(
                transaction_type__in=["purchase", "withdrawal"]
            ).aggregate(total=Sum("amount"))["total"]
            or 0
        )

        total_deposited = (
            transactions.filter(transaction_type="deposit").aggregate(
                total=Sum("amount")
            )["total"]
            or 0
        )

        # Monthly spending by category
        monthly_spending = {}
        for trans in transactions.filter(transaction_type="purchase"):
            category = trans.merchant_category or "other"
            monthly_spending[category] = (
                monthly_spending.get(category, 0) + trans.amount
            )

        return Response(
            {
                "total_cards": total_cards,
                "active_cards": active_cards,
                "cards": CardSerializer(cards, many=True).data,
                "spending": {
                    "total_spent_30d": total_spent,
                    "total_deposited_30d": total_deposited,
                    "net_spent_30d": total_spent - total_deposited,
                    "by_category": monthly_spending,
                },
                "transactions_count_30d": transactions.count(),
            }
        )


class CardFeeView(generics.ListAPIView):
    """
    List card fees
    """

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = CardFeeSerializer

    def get_queryset(self):
        card_id = self.kwargs.get("card_id")
        card = get_object_or_404(Card, id=card_id, user=self.request.user)
        return CardFee.objects.filter(card=card, is_active=True).filter(
            Q(applies_until__isnull=True) | Q(applies_until__gte=timezone.now().date())
        )


class UserCardSummaryView(APIView):
    """Get comprehensive summary of user's cards"""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user

        return Response(
            {
                "cards": {
                    "total": user.cards.count(),
                    "active": user.cards.filter(status="active").count(),
                    "inactive": user.cards.filter(status="inactive").count(),
                    "blocked": user.cards.filter(status="blocked").count(),
                    "expired": user.cards.filter(status="expired").count(),
                },
                "financial": {
                    "total_balance": user.get_total_balance(),
                    "total_credit_limit": user.get_total_credit_limit(),
                    "available_credit": user.get_total_credit_limit()
                    + user.get_total_balance(),
                    "total_utilization": user.cards.aggregate(
                        avg=models.Avg("credit_limit")
                    )["avg"]
                    or 0,
                },
                "recent_transactions": user.get_recent_transactions(5),
                "monthly_spending": user.get_monthly_spending(),
                "cards": CardSerializer(user.cards.all(), many=True).data,
            }
        )


class CardOwnershipCheckView(APIView):
    """Check if user owns a specific card"""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, card_id):
        try:
            card = Card.objects.get(id=card_id)
            is_owner = card.is_user_owner(request.user)

            return Response(
                {
                    "card_id": card.id,
                    "card_number": card.mask_card_number(),
                    "is_owner": is_owner,
                    "user_owns": is_owner,
                    "owner_email": card.user.email if is_owner else None,
                }
            )
        except Card.DoesNotExist:
            return Response(
                {"error": "Card not found"}, status=status.HTTP_404_NOT_FOUND
            )
