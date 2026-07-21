from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'qmc_portal.core'
    verbose_name = 'QMC Portal Core'

    def ready(self):
        from .csv_import import auto_import_if_needed
        auto_import_if_needed()