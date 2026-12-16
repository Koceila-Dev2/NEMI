"""Routes of the internal API, mounted under /api/internal/."""

from django.urls import path

from api import views

app_name = "api"

urlpatterns = [
    path("requests/", views.RequestCreateView.as_view(), name="requests"),
    path("requests/due-soon/", views.DueSoonView.as_view(), name="due-soon"),
    path("requests/by-thread/<str:thread_id>/", views.ByThreadView.as_view(), name="by-thread"),
    path(
        "requests/<int:request_id>/classification/",
        views.ClassificationStubView.as_view(),
        name="classification",
    ),
    path(
        "requests/<int:request_id>/occurrences/",
        views.OccurrencesStubView.as_view(),
        name="occurrences",
    ),
    path(
        "requests/<int:request_id>/transitions/",
        views.TransitionStubView.as_view(),
        name="transitions",
    ),
    path("requests/<int:request_id>/mails/", views.MailView.as_view(), name="mails"),
    path("requests/<int:request_id>/proofs/", views.ProofsStubView.as_view(), name="proofs"),
    path("requests/<int:request_id>/close/", views.CloseStubView.as_view(), name="close"),
    path("connectors/supabase/find/", views.SupabaseFindStubView.as_view(), name="supabase-find"),
    path(
        "connectors/supabase/delete/",
        views.SupabaseDeleteStubView.as_view(),
        name="supabase-delete",
    ),
]
