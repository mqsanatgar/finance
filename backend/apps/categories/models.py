# apps/categories/models.py
from decimal import Decimal

# Import from accounts
from apps.accounts.models import User

# Import from core
from core.models import BaseModel, SoftDeleteMixin
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Sum
from django.utils.translation import gettext_lazy as _

# Import validators from categories (not core)
from .validators import validate_color_hex


class CategoryType(models.TextChoices):
    """Category type choices"""

    INCOME = "income", _("Income")
    EXPENSE = "expense", _("Expense")
    TRANSFER = "transfer", _("Transfer")
    SAVINGS = "savings", _("Savings")
    INVESTMENT = "investment", _("Investment")


class CategoryIcon(models.TextChoices):
    """Predefined category icons"""

    # Food & Dining
    RESTAURANT = "restaurant", _("Restaurant")
    FAST_FOOD = "fast_food", _("Fast Food")
    COFFEE = "coffee", _("Coffee")
    GROCERY = "grocery", _("Grocery")
    ALCOHOL = "alcohol", _("Alcohol")

    # Transportation
    CAR = "car", _("Car")
    BUS = "bus", _("Bus")
    TRAIN = "train", _("Train")
    PLANE = "plane", _("Plane")
    TAXI = "taxi", _("Taxi")
    FUEL = "fuel", _("Fuel")
    PARKING = "parking", _("Parking")

    # Shopping
    SHOPPING = "shopping", _("Shopping")
    CLOTHES = "clothes", _("Clothes")
    ELECTRONICS = "electronics", _("Electronics")
    BOOKS = "books", _("Books")
    GIFTS = "gifts", _("Gifts")

    # Home
    RENT = "rent", _("Rent")
    MORTGAGE = "mortgage", _("Mortgage")
    UTILITIES = "utilities", _("Utilities")
    INTERNET = "internet", _("Internet")
    PHONE = "phone", _("Phone")
    TV = "tv", _("TV")
    REPAIRS = "repairs", _("Repairs")

    # Health
    MEDICAL = "medical", _("Medical")
    DENTAL = "dental", _("Dental")
    PHARMACY = "pharmacy", _("Pharmacy")
    FITNESS = "fitness", _("Fitness")
    INSURANCE = "insurance", _("Insurance")

    # Entertainment
    MOVIES = "movies", _("Movies")
    MUSIC = "music", _("Music")
    GAMES = "games", _("Games")
    SPORTS = "sports", _("Sports")
    CONCERTS = "concerts", _("Concerts")
    HOBBIES = "hobbies", _("Hobbies")

    # Education
    TUITION = "tuition", _("Tuition")
    BOOKS_EDU = "books_edu", _("Books & Supplies")
    TRAINING = "training", _("Training")
    COURSES = "courses", _("Online Courses")

    # Income
    SALARY = "salary", _("Salary")
    FREELANCE = "freelance", _("Freelance")
    INVESTMENT_INCOME = "investment_income", _("Investment Income")
    RENTAL_INCOME = "rental_income", _("Rental Income")
    REFUND = "refund", _("Refund")
    GIFT = "gift", _("Gift")

    # Transfers
    TRANSFER = "transfer", _("Transfer")
    PAYMENT = "payment", _("Payment")

    # Savings
    SAVINGS = "savings", _("Savings")
    EMERGENCY = "emergency", _("Emergency Fund")
    RETIREMENT = "retirement", _("Retirement")

    # Other
    OTHER = "other", _("Other")
    MISC = "misc", _("Miscellaneous")


class Category(BaseModel, SoftDeleteMixin):
    """
    Main Category model for organizing expenses and income
    """

    # Basic Information
    name = models.CharField(
        max_length=100,
        db_index=True,
        help_text="Category name (e.g., Groceries, Rent, Salary)",
    )

    description = models.TextField(
        blank=True, help_text="Detailed description of the category"
    )

    category_type = models.CharField(
        max_length=20,
        choices=CategoryType.choices,
        default=CategoryType.EXPENSE,
        db_index=True,
        help_text="Type of category (Income, Expense, etc.)",
    )

    icon = models.CharField(
        max_length=50,
        choices=CategoryIcon.choices,
        default=CategoryIcon.OTHER,
        help_text="Icon representing the category",
    )

    color = models.CharField(
        max_length=7,
        default="#6B7280",
        validators=[validate_color_hex],
        help_text="Color code in hex format (e.g., #FF5733)",
    )

    # Parent-Child Relationship
    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="subcategories",
        help_text="Parent category for hierarchical organization",
    )

    # User Association
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="categories",
        null=True,
        blank=True,
        help_text="User who owns this category (null for system categories)",
    )

    is_system = models.BooleanField(
        default=False, help_text="Is this a system-defined category?"
    )

    is_active = models.BooleanField(
        default=True, help_text="Is this category active for use?"
    )

    is_default = models.BooleanField(
        default=False, help_text="Is this a default category for new users?"
    )

    # Budget Settings
    monthly_budget = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
        help_text="Monthly budget limit for this category",
    )

    weekly_budget = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
        help_text="Weekly budget limit for this category",
    )

    daily_budget = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
        help_text="Daily budget limit for this category",
    )

    budget_frequency = models.CharField(
        max_length=20,
        choices=[
            ("daily", "Daily"),
            ("weekly", "Weekly"),
            ("monthly", "Monthly"),
            ("yearly", "Yearly"),
        ],
        default="monthly",
        help_text="Budget reset frequency",
    )

    # Budget Tracking
    budget_spent = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0.00,
        help_text="Amount spent in current budget period",
    )

    budget_period_start = models.DateTimeField(
        null=True, blank=True, help_text="Start of current budget period"
    )

    budget_period_end = models.DateTimeField(
        null=True, blank=True, help_text="End of current budget period"
    )

    # Notifications
    notify_on_budget_exceed = models.BooleanField(
        default=True, help_text="Send notification when budget is exceeded"
    )

    budget_threshold = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=80.00,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Percentage threshold for budget notifications",
    )

    # Meta
    emoji = models.CharField(
        max_length=10, blank=True, help_text="Emoji representation of the category"
    )

    metadata = models.JSONField(
        default=dict, blank=True, help_text="Additional category metadata"
    )

    class Meta:
        db_table = "categories_category"
        verbose_name = _("Category")
        verbose_name_plural = _("Categories")
        ordering = ["category_type", "name"]
        unique_together = [["user", "name", "category_type"]]
        indexes = [
            models.Index(fields=["user", "category_type"]),
            models.Index(fields=["name", "category_type"]),
            models.Index(fields=["user", "is_active"]),
            models.Index(fields=["parent", "category_type"]),
        ]

    def __str__(self):
        return f"{self.get_category_type_display()}: {self.name}"

    def save(self, *args, **kwargs):
        """Auto-set emoji from icon if not provided"""
        if not self.emoji and self.icon:
            emoji_map = {
                CategoryIcon.RESTAURANT: "🍽️",
                CategoryIcon.FAST_FOOD: "🍔",
                CategoryIcon.COFFEE: "☕",
                CategoryIcon.GROCERY: "🛒",
                CategoryIcon.CAR: "🚗",
                CategoryIcon.BUS: "🚌",
                CategoryIcon.TRAIN: "🚄",
                CategoryIcon.PLANE: "✈️",
                CategoryIcon.TAXI: "🚕",
                CategoryIcon.FUEL: "⛽",
                CategoryIcon.PARKING: "🅿️",
                CategoryIcon.SHOPPING: "🛍️",
                CategoryIcon.CLOTHES: "👕",
                CategoryIcon.ELECTRONICS: "💻",
                CategoryIcon.BOOKS: "📚",
                CategoryIcon.GIFTS: "🎁",
                CategoryIcon.RENT: "🏠",
                CategoryIcon.MORTGAGE: "🏡",
                CategoryIcon.UTILITIES: "💡",
                CategoryIcon.INTERNET: "🌐",
                CategoryIcon.PHONE: "📱",
                CategoryIcon.TV: "📺",
                CategoryIcon.REPAIRS: "🔧",
                CategoryIcon.MEDICAL: "🏥",
                CategoryIcon.DENTAL: "🦷",
                CategoryIcon.PHARMACY: "💊",
                CategoryIcon.FITNESS: "🏋️",
                CategoryIcon.INSURANCE: "🛡️",
                CategoryIcon.MOVIES: "🎬",
                CategoryIcon.MUSIC: "🎵",
                CategoryIcon.GAMES: "🎮",
                CategoryIcon.SPORTS: "⚽",
                CategoryIcon.CONCERTS: "🎤",
                CategoryIcon.HOBBIES: "🎨",
                CategoryIcon.TUITION: "🎓",
                CategoryIcon.BOOKS_EDU: "📖",
                CategoryIcon.TRAINING: "📋",
                CategoryIcon.COURSES: "💻",
                CategoryIcon.SALARY: "💰",
                CategoryIcon.FREELANCE: "💻",
                CategoryIcon.INVESTMENT_INCOME: "📈",
                CategoryIcon.RENTAL_INCOME: "🏢",
                CategoryIcon.REFUND: "↩️",
                CategoryIcon.GIFT: "🎁",
                CategoryIcon.TRANSFER: "🔄",
                CategoryIcon.PAYMENT: "💳",
                CategoryIcon.SAVINGS: "🏦",
                CategoryIcon.EMERGENCY: "🚨",
                CategoryIcon.RETIREMENT: "🏖️",
                CategoryIcon.OTHER: "📌",
                CategoryIcon.MISC: "📎",
            }
            self.emoji = emoji_map.get(self.icon, "📌")

        # Ensure budget period is set
        if self.monthly_budget and not self.budget_period_start:
            from django.utils import timezone

            now = timezone.now()
            self.budget_period_start = now.replace(
                day=1, hour=0, minute=0, second=0, microsecond=0
            )
            from dateutil.relativedelta import relativedelta

            self.budget_period_end = (
                self.budget_period_start
                + relativedelta(months=1)
                - timezone.timedelta(seconds=1)
            )

        super().save(*args, **kwargs)

    def get_child_categories(self):
        """Get all subcategories"""
        return self.subcategories.filter(is_active=True)

    def get_all_children(self):
        """Get all nested subcategories recursively"""
        children = list(self.subcategories.filter(is_active=True))
        for child in children:
            children.extend(child.get_all_children())
        return children

    def get_total_spent(self, start_date=None, end_date=None):
        """Get total spent in this category"""
        from apps.transactions.models import (
            Transaction,
        )  # Will import after transactions app is created

        queryset = Transaction.objects.filter(
            category=self, transaction_type="expense", status="completed"
        )

        if start_date:
            queryset = queryset.filter(transaction_date__gte=start_date)
        if end_date:
            queryset = queryset.filter(transaction_date__lte=end_date)

        return queryset.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")

    def get_budget_remaining(self):
        """Get remaining budget for current period"""
        if not self.monthly_budget:
            return None

        spent = self.budget_spent or Decimal("0.00")
        return self.monthly_budget - spent

    def get_budget_percentage(self):
        """Get percentage of budget used"""
        if not self.monthly_budget or self.monthly_budget == 0:
            return 0

        spent = self.budget_spent or Decimal("0.00")
        return float((spent / self.monthly_budget) * 100)

    def is_budget_exceeded(self):
        """Check if budget has been exceeded"""
        if not self.monthly_budget:
            return False
        return self.budget_spent > self.monthly_budget

    def reset_budget(self):
        """Reset budget spending for new period"""
        self.budget_spent = Decimal("0.00")
        self.save()

    def add_spending(self, amount):
        """Add spending to category budget"""
        self.budget_spent = (self.budget_spent or Decimal("0.00")) + amount
        self.save()

    def get_transaction_count(self, start_date=None, end_date=None):
        """Get transaction count for this category"""
        from apps.transactions.models import Transaction

        queryset = Transaction.objects.filter(category=self, status="completed")

        if start_date:
            queryset = queryset.filter(transaction_date__gte=start_date)
        if end_date:
            queryset = queryset.filter(transaction_date__lte=end_date)

        return queryset.count()


class CategoryBudgetHistory(BaseModel):
    """
    Track budget history for categories
    """

    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name="budget_history"
    )

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="budget_histories"
    )

    period_start = models.DateTimeField()
    period_end = models.DateTimeField()

    budgeted_amount = models.DecimalField(
        max_digits=12, decimal_places=2, validators=[MinValueValidator(0)]
    )

    spent_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)

    is_completed = models.BooleanField(
        default=False, help_text="Is this budget period completed?"
    )

    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "categories_budget_history"
        verbose_name = _("Budget History")
        verbose_name_plural = _("Budget Histories")
        ordering = ["-period_start"]
        unique_together = [["category", "period_start", "period_end"]]

    def __str__(self):
        return f"{self.category.name} - {self.period_start.strftime('%Y-%m')}"


class CategoryRule(BaseModel):
    """
    Auto-categorization rules based on keywords, merchant, etc.
    """

    class RuleType(models.TextChoices):
        KEYWORD = "keyword", _("Keyword Match")
        MERCHANT = "merchant", _("Merchant Name")
        AMOUNT = "amount", _("Amount Range")
        DESCRIPTION = "description", _("Description Match")

    class MatchType(models.TextChoices):
        CONTAINS = "contains", _("Contains")
        EXACT = "exact", _("Exact Match")
        STARTS_WITH = "starts_with", _("Starts With")
        ENDS_WITH = "ends_with", _("Ends With")
        REGEX = "regex", _("Regular Expression")

    # Relationships
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="category_rules"
    )

    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name="rules"
    )

    # Rule Definition
    rule_type = models.CharField(
        max_length=20, choices=RuleType.choices, default=RuleType.KEYWORD
    )

    match_type = models.CharField(
        max_length=20, choices=MatchType.choices, default=MatchType.CONTAINS
    )

    match_value = models.CharField(max_length=255, help_text="Value to match against")

    # Conditions
    amount_min = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
    )

    amount_max = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
    )

    # Priority
    priority = models.IntegerField(
        default=0, help_text="Higher priority rules are applied first"
    )

    is_active = models.BooleanField(default=True)

    # Metadata
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "categories_rule"
        verbose_name = _("Category Rule")
        verbose_name_plural = _("Category Rules")
        ordering = ["-priority", "created_at"]
        unique_together = [["user", "rule_type", "match_value"]]

    def __str__(self):
        return f"{self.get_rule_type_display()}: {self.match_value} -> {self.category.name}"

    def matches(self, transaction_data):
        """Check if a transaction matches this rule"""

        if not self.is_active:
            return False

        # Get the value to check based on rule type
        if self.rule_type == RuleType.KEYWORD:
            check_value = transaction_data.get("description", "")
        elif self.rule_type == RuleType.MERCHANT:
            check_value = transaction_data.get("merchant_name", "")
        elif self.rule_type == RuleType.DESCRIPTION:
            check_value = transaction_data.get("description", "")
        elif self.rule_type == RuleType.AMOUNT:
            amount = transaction_data.get("amount", 0)
            if self.amount_min and amount < self.amount_min:
                return False
            if self.amount_max and amount > self.amount_max:
                return False
            return True
        else:
            return False

        # Apply match type
        if self.match_type == MatchType.CONTAINS:
            return self.match_value.lower() in str(check_value).lower()
        elif self.match_type == MatchType.EXACT:
            return str(check_value).lower() == self.match_value.lower()
        elif self.match_type == MatchType.STARTS_WITH:
            return str(check_value).lower().startswith(self.match_value.lower())
        elif self.match_type == MatchType.ENDS_WITH:
            return str(check_value).lower().endswith(self.match_value.lower())
        elif self.match_type == MatchType.REGEX:
            import re

            return bool(re.match(self.match_value, str(check_value), re.IGNORECASE))

        return False


class CategorySummary(BaseModel):
    """
    Pre-computed category summaries for quick reporting
    """

    class PeriodType(models.TextChoices):
        DAILY = "daily", _("Daily")
        WEEKLY = "weekly", _("Weekly")
        MONTHLY = "monthly", _("Monthly")
        QUARTERLY = "quarterly", _("Quarterly")
        YEARLY = "yearly", _("Yearly")

    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name="summaries"
    )

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="category_summaries"
    )

    period_type = models.CharField(
        max_length=20, choices=PeriodType.choices, default=PeriodType.MONTHLY
    )

    period_start = models.DateTimeField()
    period_end = models.DateTimeField()

    total_transactions = models.IntegerField(default=0)
    total_spent = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)

    average_transaction = models.DecimalField(
        max_digits=12, decimal_places=2, default=0.00
    )

    max_transaction = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)

    min_transaction = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)

    top_merchants = models.JSONField(
        default=list, help_text="Top merchants for this period"
    )

    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "categories_summary"
        verbose_name = _("Category Summary")
        verbose_name_plural = _("Category Summaries")
        ordering = ["-period_start"]
        unique_together = [["category", "period_type", "period_start"]]
        indexes = [
            models.Index(fields=["user", "period_type", "period_start"]),
            models.Index(fields=["category", "period_start"]),
        ]

    def __str__(self):
        return f"{self.category.name} - {self.get_period_type_display()}: {self.period_start.strftime('%Y-%m-%d')}"
