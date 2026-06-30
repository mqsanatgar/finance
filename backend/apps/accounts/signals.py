from django.conf import settings
from django.core.mail import send_mail
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.template.loader import render_to_string
from django.utils.html import strip_tags

from .models import User, UserProfile


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """
    Create user profile when a new user is created
    """
    if created:
        UserProfile.objects.create(user=instance)


@receiver(post_save, sender=User)
def send_welcome_email(sender, instance, created, **kwargs):
    """
    Send welcome email to new users
    """
    if created:
        subject = "Welcome to Our Platform!"
        html_message = render_to_string(
            "emails/welcome.html",
            {
                "user": instance,
                "site_name": "Your Site",
            },
        )
        plain_message = strip_tags(html_message)

        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[instance.email],
            html_message=html_message,
            fail_silently=True,
        )


@receiver(pre_save, sender=User)
def track_user_changes(sender, instance, **kwargs):
    """
    Track changes to user model
    """
    if instance.pk:
        old = sender.objects.get(pk=instance.pk)
        changes = {}

        # Check for field changes
        fields_to_track = [
            "email",
            "phone_number",
            "first_name",
            "last_name",
            "address_line1",
            "city",
            "state",
            "country",
        ]

        for field in fields_to_track:
            old_value = getattr(old, field)
            new_value = getattr(instance, field)
            if old_value != new_value:
                changes[field] = {"old": old_value, "new": new_value}

        if changes:
            # Log changes (you can create a model for this)
            pass
