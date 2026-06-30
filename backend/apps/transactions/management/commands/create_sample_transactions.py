# apps/transactions/management/commands/create_sample_transactions.py
import random
from datetime import timedelta
from decimal import Decimal

from apps.cards.models import Card
from apps.categories.models import Category
from apps.transactions.models import Transaction
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

User = get_user_model()


class Command(BaseCommand):
    """
    Management command to create sample transactions for testing.
    Usage: python manage.py create_sample_transactions
    """

    help = "Create sample transactions for testing"

    def add_arguments(self, parser):
        parser.add_argument(
            "--user", type=str, help="User email to create transactions for"
        )
        parser.add_argument(
            "--count", type=int, default=20, help="Number of transactions to create"
        )

    def handle(self, *args, **options):
        """
        Create sample transactions.
        """
        # Get user
        user_email = options.get("user")
        if not user_email:
            self.stdout.write(self.style.ERROR("❌ --user is required"))
            return

        try:
            user = User.objects.get(email=user_email)
        except User.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f"❌ User with email {user_email} not found")
            )
            return

        count = options.get("count", 20)

        # Get categories and cards
        expense_categories = Category.objects.filter(
            user=user, category_type="expense"
        )[:10]

        income_categories = Category.objects.filter(user=user, category_type="income")[
            :5
        ]

        cards = Card.objects.filter(user=user)[:3]

        if not expense_categories:
            self.stdout.write(
                self.style.WARNING("⚠️ No expense categories found for user")
            )
            return

        self.stdout.write(f"📝 Creating {count} sample transactions for {user.email}")

        created = 0
        for i in range(count):
            # Randomly choose expense or income (80% expense, 20% income)
            if random.random() < 0.8:
                transaction_type = "expense"
                category = (
                    random.choice(expense_categories) if expense_categories else None
                )
                amount = Decimal(random.uniform(5, 200))
                merchant_names = [
                    "Amazon",
                    "Walmart",
                    "Target",
                    "Starbucks",
                    "Uber",
                    "Netflix",
                    "Spotify",
                    "Apple Store",
                    "Google",
                    "Microsoft",
                ]
                merchant = random.choice(merchant_names)
            else:
                transaction_type = "income"
                category = (
                    random.choice(income_categories) if income_categories else None
                )
                amount = Decimal(random.uniform(100, 5000))
                merchant = "Paycheck" if random.random() < 0.7 else "Freelance"

            # Random date within the last 30 days
            days_ago = random.randint(0, 30)
            transaction_date = timezone.now() - timedelta(days=days_ago)

            # Create transaction
            Transaction.objects.create(
                user=user,
                card=random.choice(cards) if cards and random.random() < 0.5 else None,
                category=category,
                transaction_type=transaction_type,
                amount=amount,
                currency="USD",
                description=(
                    f"{merchant} Purchase"
                    if transaction_type == "expense"
                    else f"{merchant} Payment"
                ),
                merchant_name=merchant if transaction_type == "expense" else "",
                payment_method="card" if random.random() < 0.6 else "bank_transfer",
                status="completed",
                transaction_date=transaction_date,
                metadata={"sample": True, "created_by": "management_command"},
            )
            created += 1

            if created % 10 == 0:
                self.stdout.write(f"  Created {created} transactions...")

        self.stdout.write(
            self.style.SUCCESS(
                f"\n✅ Created {created} sample transactions successfully!"
            )
        )
