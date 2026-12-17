<!--
Title: the ticket IDs and a short summary, for example "T1-T6: Django core and internal API".
Target: `integration` (from `backend` or `frontend`), or `main` (from `integration`, release only).
-->

## Tickets

<!-- The tickets this pull request covers, with their issues, for example J1 (#32), J2 (#33). List any dependency that is not merged yet. -->

## What

## Why

## How to test

1.

## Checklist

- [ ] The ticket's acceptance criterion is met
- [ ] `ruff check .` and `ruff format --check .` pass
- [ ] `pytest` passes, with a test for each new business rule
- [ ] Follows `docs/contract.md` (no contract change, or one agreed by the team)
- [ ] Replaying the same call, workflow or click creates no duplicate
- [ ] Migrations are reversible (if any)
- [ ] No secret committed, new variables documented in `.env.example`
- [ ] No personal data in logs
- [ ] README updated if the visible behaviour changed
- [ ] Changes to another member's area are listed below

## Notes for the reviewer

<!-- Changes outside your area, known limits, screenshots for UI changes. -->
