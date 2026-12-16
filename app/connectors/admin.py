"""Admin for connectors."""

from django.contrib import admin

from connectors.models import Connector


@admin.register(Connector)
class ConnectorAdmin(admin.ModelAdmin):
    list_display = ["organization", "system", "enabled", "mode", "credential_ref"]
    list_filter = ["system", "enabled", "mode"]
