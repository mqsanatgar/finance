# apps/cards/views.py
from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView


# Placeholder views until you implement the full ones
class CardListView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response({"message": "Card list endpoint", "cards": []})


class CardDetailView(generics.RetrieveAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        return Response({"message": f"Card detail for ID: {pk}", "card": None})


class CardTransactionListView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response({"message": "Transaction list endpoint", "transactions": []})


class CardTransactionDetailView(generics.RetrieveAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        return Response(
            {"message": f"Transaction detail for ID: {pk}", "transaction": None}
        )


class CardActionView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, card_id, action):
        return Response(
            {
                "message": f"Action {action} performed on card {card_id}",
                "card_id": card_id,
                "action": action,
            }
        )


class CardStatsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response(
            {
                "message": "Card statistics",
                "stats": {"total_cards": 0, "active_cards": 0},
            }
        )
