# apps/transactions/apps.py
from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class TransactionsConfig(AppConfig):
    """
    Configuration class for the Transactions app.
    """

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.transactions"
    verbose_name = _("Transactions")
    verbose_name_plural = _("Transactions")

    def ready(self):
        """
        Called when the app is ready.
        Import signals and perform any app initialization.
        """
        # Import signals
        try:
            import apps.transactions.signals
        except ImportError:
            pass

        # Register any app-specific tasks or configurations
        self._register_app_settings()
        self._setup_default_data()

    def _register_app_settings(self):
        """
        Register app-specific settings with default values.
        """
        from django.conf import settings

        # Default settings
        defaults = {
            "TRANSACTIONS_EXPORT_FORMATS": ["csv", "xlsx", "pdf"],
            "TRANSACTIONS_MAX_ATTACHMENTS": 5,
            "TRANSACTIONS_MAX_FILE_SIZE": 5242880,  # 5MB
            "TRANSACTIONS_ALLOWED_FILE_TYPES": [
                "image/jpeg",
                "image/png",
                "image/gif",
                "application/pdf",
                "application/msword",
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            ],
            "TRANSACTIONS_BUDGET_ALERT_THRESHOLD": 80,  # 80% of budget
            "TRANSACTIONS_RECURRING_PROCESS_HOUR": 0,  # Midnight
            "TRANSACTIONS_DEFAULT_PAGE_SIZE": 20,
        }

        # Apply defaults if not already set in project settings
        for key, value in defaults.items():
            if not hasattr(settings, key):
                setattr(settings, key, value)

    def _setup_default_data(self):
        """
        Setup any default data needed for the app.
        This can include creating default transaction types or categories.
        """
        # This is where you could create default data
        # but it's better to use migrations or fixtures
        pass
