# apps/transactions/management/commands/process_recurring.py
import logging

from apps.transactions.models import RecurringTransaction
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    """
    Management command to process recurring transactions.
    Usage: python manage.py process_recurring
    """

    help = "Process recurring transactions"

    def add_arguments(self, parser):
        parser.add_argument(
            "--days",
            type=int,
            default=1,
            help="Number of days to look ahead for processing",
        )

    def handle(self, *args, **options):
        """
        Process all recurring transactions that are due.
        """
        days = options["days"]
        now = timezone.now()
        deadline = now + timezone.timedelta(days=days)

        self.stdout.write(
            f"🔍 Processing recurring transactions due before {deadline.strftime('%Y-%m-%d %H:%M')}"
        )

        # Get all active recurring transactions due
        recurring_transactions = RecurringTransaction.objects.filter(
            is_active=True, next_date__lte=deadline
        ).select_related("user", "category", "card")

        count = 0
        errors = 0

        for recurring in recurring_transactions:
            try:
                with transaction.atomic():
                    # Process the recurring transaction
                    transaction_obj = recurring.process()
                    if transaction_obj:
                        count += 1
                        self.stdout.write(
                            self.style.SUCCESS(
                                f"✅ Processed: {recurring.name} - {transaction_obj.transaction_id}"
                            )
                        )
                    else:
                        self.stdout.write(
                            self.style.WARNING(
                                f"⚠️ Could not process: {recurring.name}"
                            )
                        )
            except Exception as e:
                errors += 1
                self.stdout.write(
                    self.style.ERROR(f"❌ Error processing {recurring.name}: {str(e)}")
                )
                logger.error(
                    f"Error processing recurring transaction {recurring.id}: {e}"
                )

        self.stdout.write(
            self.style.SUCCESS(f"\n✅ Processed {count} recurring transactions")
        )

        if errors > 0:
            self.stdout.write(self.style.ERROR(f"❌ {errors} errors occurred"))
