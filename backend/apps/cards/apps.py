from django.apps import AppConfig


class CardsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.cards"
    verbose_name = "Cards"

    def ready(self):
        # Import signals if any
        # import apps.cards.signals
        pass
