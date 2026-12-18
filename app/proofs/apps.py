from django.apps import AppConfig


class ProofsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "proofs"

    def ready(self) -> None:
        from proofs import checks  # noqa: F401  (registers the system checks)
