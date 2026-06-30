
from rest_framework import serializers

from .models import Category, CategoryBudgetHistory, CategoryRule, CategorySummary


class CategorySerializer(serializers.ModelSerializer):
    """Main Category serializer"""

    subcategories = serializers.SerializerMethodField()
    total_spent = serializers.SerializerMethodField()
    budget_remaining = serializers.SerializerMethodField()
    budget_percentage = serializers.SerializerMethodField()
    is_budget_exceeded = serializers.SerializerMethodField()
    category_type_display = serializers.SerializerMethodField()
    icon_display = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = [
            "id",
            "name",
            "description",
            "category_type",
            "category_type_display",
            "icon",
            "icon_display",
            "color",
            "emoji",
            "parent",
            "subcategories",
            "user",
            "is_system",
            "is_active",
            "is_default",
            "monthly_budget",
            "weekly_budget",
            "daily_budget",
            "budget_frequency",
            "budget_spent",
            "budget_period_start",
            "budget_period_end",
            "total_spent",
            "budget_remaining",
            "budget_percentage",
            "is_budget_exceeded",
            "notify_on_budget_exceed",
            "budget_threshold",
            "metadata",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "user",
            "budget_spent",
            "budget_period_start",
            "budget_period_end",
            "total_spent",
            "budget_remaining",
            "budget_percentage",
            "is_budget_exceeded",
            "created_at",
            "updated_at",
        ]

    def get_subcategories(self, obj):
        return CategorySerializer(obj.get_child_categories(), many=True).data

    def get_total_spent(self, obj):
        return obj.get_total_spent()

    def get_budget_remaining(self, obj):
        return obj.get_budget_remaining()

    def get_budget_percentage(self, obj):
        return obj.get_budget_percentage()

    def get_is_budget_exceeded(self, obj):
        return obj.is_budget_exceeded()

    def get_category_type_display(self, obj):
        return obj.get_category_type_display()

    def get_icon_display(self, obj):
        return obj.get_icon_display()


class CategoryCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating categories"""

    class Meta:
        model = Category
        fields = [
            "name",
            "description",
            "category_type",
            "icon",
            "color",
            "parent",
            "emoji",
            "is_default",
            "monthly_budget",
            "weekly_budget",
            "daily_budget",
            "budget_frequency",
            "notify_on_budget_exceed",
            "budget_threshold",
            "metadata",
        ]

    def validate(self, data):
        """Validate category creation"""
        request = self.context.get("request")
        if request and request.user:
            # Check for duplicate category names for this user
            if Category.objects.filter(
                user=request.user,
                name__iexact=data.get("name"),
                category_type=data.get("category_type"),
            ).exists():
                raise serializers.ValidationError(
                    {
                        "name": f"A category with name '{data.get('name')}' and type '{data.get('category_type')}' already exists"
                    }
                )
        return data

    def create(self, validated_data):
        """Create category with user"""
        validated_data["user"] = self.context["request"].user
        return super().create(validated_data)


class CategoryRuleSerializer(serializers.ModelSerializer):
    """Category Rule serializer"""

    class Meta:
        model = CategoryRule
        fields = "__all__"
        read_only_fields = ["id", "user", "created_at", "updated_at"]


class CategoryBudgetHistorySerializer(serializers.ModelSerializer):
    """Budget History serializer"""

    category_name = serializers.SerializerMethodField()

    class Meta:
        model = CategoryBudgetHistory
        fields = "__all__"
        read_only_fields = ["id", "user", "created_at", "updated_at"]

    def get_category_name(self, obj):
        return obj.category.name


class CategorySummarySerializer(serializers.ModelSerializer):
    """Category Summary serializer"""

    category_name = serializers.SerializerMethodField()

    class Meta:
        model = CategorySummary
        fields = "__all__"
        read_only_fields = ["id", "user", "created_at", "updated_at"]

    def get_category_name(self, obj):
        return obj.category.name


class CategoryBulkCreateSerializer(serializers.Serializer):
    """Serializer for bulk category creation"""

    categories = CategoryCreateSerializer(many=True)

    def create(self, validated_data):
        """Create multiple categories at once"""
        request = self.context.get("request")
        created_categories = []
        errors = []

        for category_data in validated_data.get("categories", []):
            try:
                category_data["user"] = request.user
                category = Category.objects.create(**category_data)
                created_categories.append(category)
            except Exception as e:
                errors.append({"data": category_data, "error": str(e)})

        return {"created": created_categories, "errors": errors}
