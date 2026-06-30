# apps/transactions/signals.py
import logging

from django.conf import settings
from django.core.mail import send_mail
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.html import strip_tags

from .models import BudgetAlert, Transaction, TransactionSplit

logger = logging.getLogger(__name__)


@receiver(post_save, sender=Transaction)
def update_category_budget_on_transaction(sender, instance, created, **kwargs):
    """
    Update category budget when a transaction is created or updated.
    """
    if instance.status == "completed" and instance.transaction_type == "expense":
        try:
            # Update category budget spending
            if instance.category:
                instance.category.budget_spent += instance.amount
                instance.category.save(update_fields=["budget_spent"])

                # Check for budget alerts
                check_budget_alerts(instance)
        except Exception as e:
            logger.error(f"Error updating category budget: {e}")


@receiver(pre_save, sender=Transaction)
def handle_transaction_status_change(sender, instance, **kwargs):
    """
    Handle transaction status changes.
    """
    if instance.pk:
        try:
            old_instance = Transaction.objects.get(pk=instance.pk)

            # If status changed from completed to something else
            if old_instance.status == "completed" and instance.status != "completed":
                # Reverse budget update if expense
                if instance.transaction_type == "expense" and instance.category:
                    instance.category.budget_spent -= instance.amount
                    instance.category.save(update_fields=["budget_spent"])

        except Transaction.DoesNotExist:
            pass


@receiver(post_save, sender=TransactionSplit)
def update_split_transaction_metadata(sender, instance, created, **kwargs):
    """
    Update transaction metadata when splits are created.
    """
    if created:
        transaction = instance.transaction

        # Update transaction to indicate it has splits
        if not transaction.metadata.get("has_splits"):
            transaction.metadata["has_splits"] = True
            transaction.metadata["split_count"] = 0

        transaction.metadata["split_count"] = TransactionSplit.objects.filter(
            transaction=transaction
        ).count()
        transaction.save(update_fields=["metadata"])


def check_budget_alerts(transaction):
    """
    Check and create budget alerts if needed.
    """
    if not transaction.category or not transaction.category.monthly_budget:
        return

    from decimal import Decimal

    from django.db.models import Sum

    # Get current month spending
    start_of_month = timezone.now().replace(
        day=1, hour=0, minute=0, second=0, microsecond=0
    )
    total_spent = Transaction.objects.filter(
        user=transaction.user,
        category=transaction.category,
        transaction_type="expense",
        status="completed",
        transaction_date__gte=start_of_month,
    ).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")

    budget = transaction.category.monthly_budget
    percentage = (total_spent / budget) * 100 if budget > 0 else 0

    # Check for budget exceeded
    if total_spent > budget:
        alert = BudgetAlert.objects.create(
            user=transaction.user,
            category=transaction.category,
            alert_type="budget_exceeded",
            message=f"Budget exceeded for {transaction.category.name}: ${total_spent:.2f} of ${budget:.2f} spent",
            data={
                "total_spent": float(total_spent),
                "budget": float(budget),
                "percentage": float(percentage),
                "transaction_id": transaction.transaction_id,
                "transaction_amount": float(transaction.amount),
            },
        )
        send_budget_alert_notification(alert)

    # Check for warning threshold (80%)
    elif (
        percentage >= 80
        and not BudgetAlert.objects.filter(
            user=transaction.user,
            category=transaction.category,
            alert_type="budget_warning",
            is_dismissed=False,
            sent_at__gte=start_of_month,
        ).exists()
    ):
        alert = BudgetAlert.objects.create(
            user=transaction.user,
            category=transaction.category,
            alert_type="budget_warning",
            message=f"Budget warning for {transaction.category.name}: {percentage:.1f}% of budget used",
            data={
                "total_spent": float(total_spent),
                "budget": float(budget),
                "percentage": float(percentage),
                "transaction_id": transaction.transaction_id,
                "transaction_amount": float(transaction.amount),
            },
        )
        send_budget_alert_notification(alert)


def send_budget_alert_notification(alert):
    """
    Send budget alert notifications via email.
    """
    try:
        subject = f"Budget Alert: {alert.get_alert_type_display()}"
        context = {
            "alert": alert,
            "user": alert.user,
            "category": alert.category,
            "site_name": getattr(settings, "SITE_NAME", "Finance Tracker"),
        }

        # Send email
        html_message = render_to_string(
            "transactions/emails/budget_alert.html", context
        )
        plain_message = strip_tags(html_message)

        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[alert.user.email],
            html_message=html_message,
            fail_silently=True,
        )

        logger.info(f"Budget alert email sent to {alert.user.email}")
    except Exception as e:
        logger.error(f"Error sending budget alert email: {e}")
