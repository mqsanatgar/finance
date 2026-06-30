import logging
from datetime import timedelta
from decimal import Decimal

from django.db.models import Q
from django.utils import timezone
from rest_framework import generics, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Category, CategoryBudgetHistory, CategoryRule
from .serializers import (
    CategoryBudgetHistorySerializer,
    CategoryBulkCreateSerializer,
    CategoryCreateSerializer,
    CategoryRuleSerializer,
    CategorySerializer,
)

logger = logging.getLogger(__name__)


class CategoryViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Categories
    """

    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.action == "create":
            return CategoryCreateSerializer
        return CategorySerializer

    def get_queryset(self):
        queryset = Category.objects.filter(
            Q(user=self.request.user) | Q(is_system=True)
        )

        # Filter by category type
        category_type = self.request.query_params.get("type")
        if category_type:
            queryset = queryset.filter(category_type=category_type)

        # Filter by parent
        parent_id = self.request.query_params.get("parent")
        if parent_id == "null":
            queryset = queryset.filter(parent__isnull=True)
        elif parent_id:
            queryset = queryset.filter(parent_id=parent_id)

        # Filter by active
        is_active = self.request.query_params.get("is_active")
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == "true")

        return queryset.select_related("parent", "user")

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=True, methods=["post"])
    def add_budget(self, request, pk=None):
        """Add or update budget for a category"""
        category = self.get_object()

        amount = request.data.get("amount")
        frequency = request.data.get("frequency", "monthly")

        if not amount:
            return Response(
                {"error": "Amount is required"}, status=status.HTTP_400_BAD_REQUEST
            )

        try:
            amount = Decimal(amount)
        except:
            return Response(
                {"error": "Invalid amount format"}, status=status.HTTP_400_BAD_REQUEST
            )

        if frequency == "monthly":
            category.monthly_budget = amount
        elif frequency == "weekly":
            category.weekly_budget = amount
        elif frequency == "daily":
            category.daily_budget = amount
        else:
            return Response(
                {"error": "Invalid frequency. Use daily, weekly, or monthly"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        category.budget_frequency = frequency
        category.save()

        return Response(
            {
                "message": "Budget updated successfully",
                "budget": amount,
                "frequency": frequency,
            }
        )

    @action(detail=True, methods=["get"])
    def budget_history(self, request, pk=None):
        """Get budget history for a category"""
        category = self.get_object()
        history = CategoryBudgetHistory.objects.filter(category=category).order_by(
            "-period_start"
        )[:12]

        serializer = CategoryBudgetHistorySerializer(history, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["get"])
    def spending_breakdown(self, request, pk=None):
        """Get spending breakdown for a category"""
        category = self.get_object()

        # Get date range
        days = int(request.query_params.get("days", 30))
        start_date = timezone.now() - timedelta(days=days)

        # Get transactions (will work after transactions app is created)
        # For now, we'll use a placeholder
        return Response(
            {
                "category": category.name,
                "total_spent": category.get_total_spent(start_date),
                "transaction_count": 0,  # Placeholder
                "period": f"Last {days} days",
            }
        )

    @action(detail=True, methods=["post"])
    def reset_budget(self, request, pk=None):
        """Reset budget spending for a category"""
        category = self.get_object()
        category.budget_spent = Decimal("0.00")
        category.save()

        return Response(
            {
                "message": "Budget reset successfully",
                "category": category.name,
                "budget_spent": category.budget_spent,
            }
        )

    def get(self, request):
        return Response(
            {"message": "Category list endpoint", "categories": []},
        )

    def post(self, request):
        return Response(
            {"message": "Category created", "category": request.data},
            status=status.HTTP_201_CREATED,
        )


class CategoryRuleViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Category Rules
    """

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = CategoryRuleSerializer

    def get_queryset(self):
        return CategoryRule.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=True, methods=["post"])
    def toggle_active(self, request, pk=None):
        """Toggle rule active status"""
        rule = self.get_object()
        rule.is_active = not rule.is_active
        rule.save()

        return Response(
            {
                "message": f"Rule {'activated' if rule.is_active else 'deactivated'}",
                "is_active": rule.is_active,
            }
        )

    @action(detail=False, methods=["post"])
    def auto_categorize(self, request):
        """Automatically categorize a transaction"""
        transaction_data = request.data
        user = request.user

        # Get all active rules for the user
        rules = CategoryRule.objects.filter(user=user, is_active=True).order_by(
            "-priority"
        )

        # Find matching rule
        for rule in rules:
            if rule.matches(transaction_data):
                return Response(
                    {
                        "matched": True,
                        "category_id": rule.category.id,
                        "category_name": rule.category.name,
                        "rule_id": rule.id,
                        "rule_description": str(rule),
                    }
                )

        return Response({"matched": False, "message": "No matching rule found"})


class CategoryBulkCreateView(generics.CreateAPIView):
    """
    Bulk create categories
    """

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = CategoryBulkCreateSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["request"] = self.request
        return context


class CategoryDefaultView(APIView):
    """
    Create default categories for a new user
    """

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        default_categories = [
            # Income categories
            {
                "name": "Salary",
                "category_type": "income",
                "icon": "salary",
                "color": "#10B981",
                "is_default": True,
            },
            {
                "name": "Freelance",
                "category_type": "income",
                "icon": "freelance",
                "color": "#34D399",
                "is_default": True,
            },
            {
                "name": "Investment",
                "category_type": "income",
                "icon": "investment_income",
                "color": "#6EE7B7",
                "is_default": True,
            },
            {
                "name": "Gifts Received",
                "category_type": "income",
                "icon": "gift",
                "color": "#A7F3D0",
                "is_default": True,
            },
            # Expense categories
            {
                "name": "Food & Dining",
                "category_type": "expense",
                "icon": "restaurant",
                "color": "#EF4444",
                "is_default": True,
            },
            {
                "name": "Groceries",
                "category_type": "expense",
                "icon": "grocery",
                "color": "#F87171",
                "is_default": True,
            },
            {
                "name": "Transportation",
                "category_type": "expense",
                "icon": "car",
                "color": "#F59E0B",
                "is_default": True,
            },
            {
                "name": "Rent",
                "category_type": "expense",
                "icon": "rent",
                "color": "#FBBF24",
                "is_default": True,
            },
            {
                "name": "Utilities",
                "category_type": "expense",
                "icon": "utilities",
                "color": "#FCD34D",
                "is_default": True,
            },
            {
                "name": "Healthcare",
                "category_type": "expense",
                "icon": "medical",
                "color": "#8B5CF6",
                "is_default": True,
            },
            {
                "name": "Entertainment",
                "category_type": "expense",
                "icon": "movies",
                "color": "#A78BFA",
                "is_default": True,
            },
            {
                "name": "Shopping",
                "category_type": "expense",
                "icon": "shopping",
                "color": "#EC4899",
                "is_default": True,
            },
            {
                "name": "Education",
                "category_type": "expense",
                "icon": "tuition",
                "color": "#F472B6",
                "is_default": True,
            },
            {
                "name": "Insurance",
                "category_type": "expense",
                "icon": "insurance",
                "color": "#14B8A6",
                "is_default": True,
            },
            # Savings categories
            {
                "name": "Emergency Fund",
                "category_type": "savings",
                "icon": "emergency",
                "color": "#3B82F6",
                "is_default": True,
            },
            {
                "name": "Retirement",
                "category_type": "savings",
                "icon": "retirement",
                "color": "#60A5FA",
                "is_default": True,
            },
            # Transfer categories
            {
                "name": "Transfers",
                "category_type": "transfer",
                "icon": "transfer",
                "color": "#6B7280",
                "is_default": True,
            },
        ]

        created_count = 0
        for cat_data in default_categories:
            cat_data["user"] = request.user
            cat_data["is_system"] = False

            # Check if category already exists
            exists = Category.objects.filter(
                user=request.user,
                name=cat_data["name"],
                category_type=cat_data["category_type"],
            ).exists()

            if not exists:
                Category.objects.create(**cat_data)
                created_count += 1

        return Response(
            {
                "message": f"Created {created_count} default categories",
                "categories_created": created_count,
            }
        )


class CategoryStatsView(APIView):
    """
    Get category statistics
    """

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response(
            {
                "message": "Category statistics",
                "stats": {
                    "total_categories": 0,
                    "income_categories": 0,
                    "expense_categories": 0,
                },
            }
        )

    def get(self, request):
        user = request.user

        # Get date range
        days = int(request.query_params.get("days", 30))
        start_date = timezone.now() - timedelta(days=days)

        # Get all categories
        categories = Category.objects.filter(
            Q(user=user) | Q(is_system=True), is_active=True
        )

        # Get spending by category (placeholder - will work after transactions)
        stats = {
            "total_categories": categories.count(),
            "income_categories": categories.filter(category_type="income").count(),
            "expense_categories": categories.filter(category_type="expense").count(),
            "savings_categories": categories.filter(category_type="savings").count(),
            "transfer_categories": categories.filter(category_type="transfer").count(),
            "categories_with_budget": categories.filter(
                Q(monthly_budget__isnull=False)
                | Q(weekly_budget__isnull=False)
                | Q(daily_budget__isnull=False)
            ).count(),
            "categories_exceeded_budget": categories.filter(
                monthly_budget__lte=Q("budget_spent")
            ).count(),
            "period": f"Last {days} days",
        }

        return Response(stats)
