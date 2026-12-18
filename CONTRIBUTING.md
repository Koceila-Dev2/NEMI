# Contributing to NEMI

How we work on this repository: branches, commits, pull requests, and what "done" means.

## Before you start a task

1. Sync with the remote and look at what changed:

   ```bash
   git fetch --all --prune
   git log --oneline --graph --all -20
   ```

2. Read the open pull requests, the [README](README.md) and the [contract](docs/contract.md).
3. Check that the tickets yours depends on are merged. If they are not, say so and code against the contract with stubs. Do not invent another interface.
4. Do not redo what already exists. If you change an area owned by someone else, say so in your pull request.

## Branches

| Branch | Content | Merges into |
| --- | --- | --- |
| `main` | Released code. Always deployable, tagged for the demo (`v1-demo`). | none |
| `integration` | Backend and frontend are tested together here. | `main` |
| `backend` | Django core (models, services, internal API, connectors) and n8n workflow exports. | `integration` |
| `frontend` | DPO pages (templates, HTMX, Tailwind, static files) and email templates. | `integration` |

```text
backend  ──┐
           ├──> integration ──> main (tag v1-demo)
frontend ──┘
```

Files that belong to neither side (docs, demo data, scripts) go through the branch of whoever works on them.

Work on each ticket in a short branch cut from your side's branch and named after the ticket, such as `feat/T7-decision-service` or `fix/J12-double-click`. Merge it back with `--no-ff`, so the history keeps one branch per ticket:

```bash
git switch frontend && git pull
git switch -c feat/J10-dashboard
# commit, then:
git switch frontend
git merge --no-ff feat/J10-dashboard
git push
git branch -d feat/J10-dashboard
```

Rules:

- `main` and `integration` only change through pull requests. Never commit to them directly.
- Never force-push a shared branch (`main`, `integration`, `backend`, `frontend`).
- Pull before you push. `git pull --rebase` only replays your own unpushed commits.
- To build on the other side's work (pages on top of the Django core, for example), wait until it is merged into `integration`, then merge `integration` into your branch. Merge, never rebase a shared branch:

  ```bash
  git switch frontend
  git pull
  git merge origin/integration
  ```

## Commits

We follow [Conventional Commits](https://www.conventionalcommits.org/), in English, with an imperative summary:

```text
<type>(<scope>): <summary>

Closes #<issue>
```

- **Types:** `feat`, `fix`, `docs`, `test`, `refactor`, `chore`, `ci`.
- **Scopes:** the app or folder you touch, such as `dsr`, `api`, `connectors`, `proofs`, `organizations`, `dashboard`, `emails`, `n8n`, `demo`, `docs`.
- **Footer:** the GitHub issue of the ticket, so every commit is linked to it. `Closes #<issue>` on the commit that finishes the ticket, `Refs #<issue>` on partial work. One keyword per issue, one per line: `Closes #23`, then `Closes #24`.

Example:

```text
feat(dsr): add transition service with allowed map

Closes #23
```

### Tickets

Every ticket is a GitHub issue titled `<ticket ID>: <summary>`, in the `v1-demo` milestone. The issue number is not the ticket ID: `T4: Transition service` is #23. Find it with:

```bash
gh issue list --state all --search "T4 in:title"
```

When a commit with `Closes #<issue>` is pushed on `backend`, `frontend` or `integration`, the [close-issues](.github/workflows/close-issues.yml) workflow closes the issue with a link to the commit. Without it, GitHub would only close the issue once the commit reaches `main`. The workflow reads commit messages only: `Closes #<issue>` in a pull request description closes nothing until `main`.

## Pull requests

- `backend` and `frontend` collect the work ticket by ticket. Once a side has a solid base, open a pull request from it into `integration`, where both sides are tested together.
- Title: the ticket IDs it covers, then a short summary, for example `T1-T6: Django core and internal API`.
- Description: what, why, and how to test. The pull request template lays it out. Until it reaches the default branch, GitHub does not fill it in: start from it with `gh pr create --base integration --body-file .github/pull_request_template.md`.
- A teammate reviews it before the merge.
- Merge with **Create a merge commit**, not squash. `backend` and `frontend` live for the whole project: after a squash merge, the next pull request would replay commits that are already in `integration`.
- `integration` goes into `main` once the end-to-end run on `integration` passes. The merge commit on `main` is tagged `v1-demo`.

## Definition of done

A ticket is done when:

- its acceptance criterion is checked;
- `ruff check .`, `ruff format --check .` and `pytest` pass;
- it is committed and pushed on `backend` or `frontend`, with `Closes #<issue>` in the footer of the commit that finishes it. The review happens on the pull request into `integration`;
- it follows [`docs/contract.md`](docs/contract.md). Any change to the contract is agreed by the whole team first;
- the README is updated if the visible behaviour changed.

## Code standards

- Python 3.12, Django 5, Django REST Framework for the internal API.
- English everywhere: code, identifiers, comments, docstrings, commits, pull requests, UI text and emails.
- `ruff` for linting and formatting, with zero errors before you push.
- Type hints on public functions, short docstrings.
- Business logic lives in `services.py`, not in views or templates.
- Every data query goes through a queryset filtered by organization. Never `Model.objects.all()` in a view.
- A `pytest-django` test for each business rule: transitions, routing, idempotency, isolation between organizations.
- Migrations are reversible.
- Idempotency: replaying a call, a workflow or a click never creates a duplicate, sends a second email or starts a second deletion. The contract lists the keys and constraints.
- No secrets in the repository. Every environment variable is documented in `.env.example`, with least privilege everywhere.
- No personal data in logs.
- n8n: one workflow per responsibility, nodes named in English, an Error Output wired on every node that calls an external system, and JSON exports in `n8n/` without credentials.
