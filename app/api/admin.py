"""Admin for stored idempotency keys."""

from django.contrib import admin

from api.models import IdempotencyKey


@admin.register(IdempotencyKey)
class IdempotencyKeyAdmin(admin.ModelAdmin):
    list_display = ["endpoint", "key", "response_status", "created_at"]
    search_fields = ["key", "endpoint"]

    def has_change_permission(self, request, obj=None) -> bool:
        return False
