"""Admin for proofs and the registry. Both are append-only: no edit from the admin."""

from django.contrib import admin

from proofs.models import DeletionProof, RegistryEntry


class ReadOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self, request) -> bool:
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False


@admin.register(DeletionProof)
class DeletionProofAdmin(ReadOnlyAdmin):
    list_display = ["request", "attempt", "system", "object", "found", "deleted", "remaining"]
    list_filter = ["system", "organization"]


@admin.register(RegistryEntry)
class RegistryEntryAdmin(ReadOnlyAdmin):
    list_display = ["request", "organization", "request_type", "outcome", "days_to_close"]
    list_filter = ["outcome", "request_type", "organization"]
