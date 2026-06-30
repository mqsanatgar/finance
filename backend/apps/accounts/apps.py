from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.accounts"  # Just 'accounts', not 'apps.accounts'
    verbose_name = "Accounts"

    def ready(self):
        pass
