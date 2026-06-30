# apps/core/managers.py
from django.db import models


class ActiveManager(models.Manager):
    """Manager that only returns active objects"""

    def get_queryset(self):
        return super().get_queryset().filter(is_active=True)


class SoftDeleteManager(models.Manager):
    """Manager that excludes soft-deleted objects"""

    def get_queryset(self):
        return super().get_queryset().filter(is_deleted=False)


class UserOwnedManager(ActiveManager):
    """Manager for user-owned objects"""

    def for_user(self, user):
        return self.get_queryset().filter(user=user)

    def active_for_user(self, user):
        return self.get_queryset().filter(user=user, is_active=True)
