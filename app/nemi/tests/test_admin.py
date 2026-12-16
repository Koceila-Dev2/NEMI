"""Every NEMI model is registered in the admin and its pages render."""

import pytest
from django.apps import apps
from django.contrib import admin
from django.test import Client
from django.urls import reverse

NEMI_APPS = ["organizations", "dsr", "connectors", "proofs", "api"]
NEMI_MODELS = [model for app in NEMI_APPS for model in apps.get_app_config(app).get_models()]


@pytest.mark.parametrize("model", NEMI_MODELS, ids=lambda model: model.__name__)
def test_model_is_registered(model) -> None:
    assert admin.site.is_registered(model)


@pytest.mark.django_db
@pytest.mark.parametrize("model", NEMI_MODELS, ids=lambda model: model.__name__)
def test_changelist_renders(admin_client: Client, model, deletion_request) -> None:
    url = reverse(f"admin:{model._meta.app_label}_{model._meta.model_name}_changelist")

    assert admin_client.get(url).status_code == 200


@pytest.mark.django_db
def test_request_detail_renders(admin_client: Client, deletion_request) -> None:
    url = reverse("admin:dsr_deletionrequest_change", args=[deletion_request.pk])

    assert admin_client.get(url).status_code == 200
