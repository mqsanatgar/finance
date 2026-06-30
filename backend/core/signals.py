# apps/core/signals.py
import logging

from django.db.models.signals import post_save, pre_delete, pre_save

logger = logging.getLogger(__name__)


class SignalMixin:
    """Mixin for signal handling"""

    @classmethod
    def connect_signals(cls):
        pre_save.connect(cls.pre_save_handler, sender=cls)
        post_save.connect(cls.post_save_handler, sender=cls)
        pre_delete.connect(cls.pre_delete_handler, sender=cls)

    @classmethod
    def pre_save_handler(cls, sender, instance, **kwargs):
        pass

    @classmethod
    def post_save_handler(cls, sender, instance, created, **kwargs):
        pass

    @classmethod
    def pre_delete_handler(cls, sender, instance, **kwargs):
        pass


# Example usage in your models:
# from apps.core.signals import SignalMixin
# class Card(models.Model, SignalMixin):
#     pass
