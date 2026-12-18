# Organization isolation

A user only ever reads the rows of the organizations they belong to (`Membership`).

- Every model linked to an organization (`DeletionRequest`, `RequestEvent`, `MailLog`,
  `DeletionProof`, `RegistryEntry`, `Connector`) has a manager with two filters:
  `Model.objects.for_user(user)` and `Model.objects.for_organization(organization)`.
  An anonymous or inactive user gets nothing.
- In a view, never use `Model.objects.all()` or `get_object_or_404(Model, pk=...)`. Use
  `organizations.scoping.OrganizationScopedMixin`: it requires a login and its
  `get_queryset()` is already filtered, so a detail page of another organization is a `404`
  (not a `403`, which would reveal that the object exists).

```python
from django.views.generic import DetailView

from dsr.models import DeletionRequest
from organizations.scoping import OrganizationScopedMixin


class RequestDetailView(OrganizationScopedMixin, DetailView):
    model = DeletionRequest
```

- For a function view: `get_object_or_404(DeletionRequest.objects.for_user(request.user), pk=pk)`.
- The internal API (`/api/internal/`) is not filtered: n8n serves every organization with the
  service token, and each call names its request.

Tests: `app/organizations/tests/test_isolation.py`.
