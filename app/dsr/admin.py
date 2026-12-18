"""Admin for deletion requests. Statuses change through the transition service, not here."""

from django.contrib import admin

from dsr.models import DeletionRequest, MailLog, RequestEvent, SlackReview


class RequestEventInline(admin.TabularInline):
    model = RequestEvent
    extra = 0
    can_delete = False
    fields = ["created_at", "from_status", "to_status", "actor", "note"]
    readonly_fields = fields

    def has_add_permission(self, request, obj=None) -> bool:
        return False


class MailLogInline(admin.TabularInline):
    model = MailLog
    extra = 0
    can_delete = False
    fields = ["created_at", "mail_type"]
    readonly_fields = fields

    def has_add_permission(self, request, obj=None) -> bool:
        return False


@admin.register(DeletionRequest)
class DeletionRequestAdmin(admin.ModelAdmin):
    list_display = ["id", "organization", "channel", "status", "ai_type", "received_at", "due_at"]
    list_filter = ["status", "channel", "ai_type", "organization"]
    search_fields = ["external_id", "thread_id"]
    date_hierarchy = "received_at"
    readonly_fields = ["status", "created_at", "updated_at", "anonymized_at"]
    inlines = [RequestEventInline, MailLogInline]


@admin.register(RequestEvent)
class RequestEventAdmin(admin.ModelAdmin):
    list_display = ["request", "from_status", "to_status", "actor", "created_at"]
    list_filter = ["actor", "to_status", "organization"]

    def has_change_permission(self, request, obj=None) -> bool:
        return False


@admin.register(MailLog)
class MailLogAdmin(admin.ModelAdmin):
    list_display = ["request", "mail_type", "created_at"]
    list_filter = ["mail_type"]

    def has_change_permission(self, request, obj=None) -> bool:
        return False


@admin.register(SlackReview)
class SlackReviewAdmin(admin.ModelAdmin):
    """Expose the review state without granting control over the approval queue."""

    list_display = ["request", "shown", "queued_at", "approved_at"]
    fields = list_display
    readonly_fields = fields
    list_filter = ["shown"]

    def has_add_permission(self, request) -> bool:
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False
