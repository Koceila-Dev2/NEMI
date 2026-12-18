# DPO pages: layout and styles

The DPO pages are Django templates with [htmx](https://htmx.org) and Tailwind CSS. The design follows the Figma file *NEMI · Maquettes UX* (pages *Foundations*, *Logo* and *Hi-fi*).

## Files

| Path | Content |
| --- | --- |
| `app/templates/base.html` | HTML skeleton: fonts, CSS, htmx, page transitions, CSRF header for htmx |
| `app/templates/layouts/app.html` | Shell of the DPO pages: dark sidebar and content area |
| `app/templates/layouts/public.html` | Pages without sidebar: sign-in, certificate |
| `app/templates/components/` | Logo, icons, trust badge, sidebar link, messages |
| `app/dashboard/templatetags/nemi_ui.py` | `{% nav_link %}` (sidebar link), `{% status_badge %}` and `{% request_badge %}` (status words and colors), `{% deadline %}` ("12 days left": green, orange from day 20, red from day 27), filters `mask_email`, `findings`, `event_text` |
| `app/static/css/input.css` | Source of the styles: Tailwind layers, components, page transitions |
| `app/static/css/nemi.css` | Built, minified CSS. Committed, so the server needs no build step |
| `tailwind.config.js` | Design tokens (colors, type, shadows) |
| `/styleguide/` | Every component on one page, served when `DEBUG` is on |

## Pages

| URL | Page | What it does |
| --- | --- | --- |
| `/accounts/login/` | Sign in (J9) | Work email (the account's username, any case) and password. Public layout |
| `/accounts/logout/` | Sign out | POST only, from the sidebar |
| `/` | Dashboard (J10) | Totals, requests waiting for the DPO (to approve, in review, in error) sorted by deadline, latest requests. Refreshes every 3 s while the tab is visible (`/board/`); a newcomer glows once |
| `/requests/<id>/` | Request detail (J11) | Assistant's summary, alerts (third party, injection, duplicate…), what was found per tool and after deletion, timeline, original message. Refreshes itself while a deletion runs |
| `/requests/<id>/decide/` | DPO decision (J12) | POST `action` = approve, reject (with `reason`), confirm, dismiss or retry, through `dsr.decisions`. Only a DPO or admin of the organization; another organization's request is a 404 |
| `/tools/` | Connected tools (J9) | Gmail, Supabase and Airtable with where their secret is kept (its name only); a DPO or an admin turns each one on or off and picks real or simulated mode (POST `/tools/<id>/`, a viewer gets a 403). The next tools show as "Coming soon" |
| `/registry/` | Proofs and register (J14) | Every closed request: outcome, turnaround, email fingerprint, certificate. Counters (J16): answered, share within the deadline, time saved (estimate, 36 min per request) |
| `/registry/export.csv` | Register export (J15) | The register as CSV for an audit: hashes, dates, outcome and certificate links, no personal data in clear |
| `/certificates/<token>/` | Erasure certificate (J13) | Public, no login: the link of the confirmation email (`proofs.services.certificate_path()`). What was deleted where, the fingerprints, the certificate's SHA-256 checked again. `certificate.json` next to it serves the canonical JSON whose SHA-256 is that fingerprint |

Every query goes through `for_user()` (see `docs/isolation.md`). Lists show emails masked (`c***@example.com`); a closed request shows "Anonymized". Approving needs a second click in a confirmation dialog, and the decision services ignore a second click anyway: n8n gets one webhook per decision.

## Build the CSS

The styles use the **standalone Tailwind CLI 3.4** (a single binary, no Node project). Install it once from the [Tailwind releases](https://github.com/tailwindlabs/tailwindcss/releases/tag/v3.4.17) (`tailwindcss-macos-arm64`, `tailwindcss-linux-x64`, …), rename it `tailwindcss` and put it on your `PATH`. Then, from the repository root:

```bash
# Once, after a change to a template, input.css or tailwind.config.js:
tailwindcss -c tailwind.config.js -i app/static/css/input.css -o app/static/css/nemi.css --minify

# Or rebuild on every save while you work:
tailwindcss -c tailwind.config.js -i app/static/css/input.css -o app/static/css/nemi.css --watch
```

Commit `nemi.css` together with the templates that use new classes: Tailwind only keeps the classes it finds in the files listed under `content` in `tailwind.config.js` (templates, template tags, `dashboard/display.py`, `nemi.js`).

The **CSS is up to date** check (`.github/workflows/css.yml`) rebuilds `nemi.css` with Tailwind 3.4.17 on every pull request and push that touches those files, and fails if the committed file differs.

## Design tokens

Each color has one meaning (Figma, *Foundations*). Use the token, never a raw hex value.

| Token | Figma name | Hex | Use |
| --- | --- | --- | --- |
| `ink` | Night ink | `#0A0A25` | Headings, text, sidebar |
| `brand` | NEMI indigo | `#573EEC` | Logo, accents, focus ring |
| `action` | Action indigo | `#2B2BA8` | Buttons, links (10.4:1 on white) |
| `success` | Compliant teal | `#0F766E` | Deleted, connected, success |
| `warning` | Deadline orange | `#C2410C` | Deadline coming (day 20), needs info, reconnect |
| `danger` | Deletion raspberry | `#BE123C` | Irreversible action, overdue (day 27), error |
| `muted` | Slate | `#5B6474` | Secondary text |
| `line` | Mist | `#E1E6F0` | Borders, dividers |
| `canvas` | Sky | `#EEF3FD` | Page background |

`brand`, `action`, `success`, `warning`, `danger` and `line` also have a `-soft` tint for badge and row backgrounds (`bg-success-soft text-success`).

Type is Inter, self-hosted: `text-h1` (32/40, extra bold), `text-h2` (24/32), `text-h3` (20/28), body 16/24, `text-sm` 14/20, `text-label` 12/16. Radius 8 px (`rounded-lg`), 999 px for badges. Icons: Lucide style, 1.5 px stroke.

## Components

| Class or template | Use |
| --- | --- |
| `.page-title`, `.page-subtitle`, `.section-title`, `.eyebrow` | Headings |
| `.card` | White block with a border and a light shadow |
| `.corner-brackets` | Adds the brand's thin corner brackets to a block (certificate) |
| `.halftone` | Dot pattern, colored by `text-*` |
| `.btn-primary`, `.btn-secondary`, `.btn-danger`, `.btn-ghost` | Buttons. Label them with a verb: "Approve deletion", never "OK" |
| `.field-label`, `.field` | Form labels and inputs |
| `.badge` | Status pill. Always dot + word, never color alone: `<span class="badge bg-warning-soft text-warning">Needs info</span>` |
| `.table-wrap` + `.table` | Tables |
| `components/logo.html` | The fading N: `{% include "components/logo.html" with size=28 wordmark=True dark=True %}` |
| `components/icon.html` | `{% include "components/icon.html" with name="plug" %}` |
| `components/trust_badge.html` | "Open-weight AI · Data stored in the EU · No training on your data", on every page. Its tooltip says what each promise covers: the model runs at Groq, whose location is not guaranteed to be in the EU, so the badge never says "EU-hosted" |

A page extends a layout and fills its blocks:

```django
{% extends "layouts/app.html" %}
{% block title %}Request #42{% endblock %}
{% block page_title %}Request from c***@example.com{% endblock %}
{% block page_subtitle %}Received on December 3 by email{% endblock %}
{% block page_actions %}<span class="badge bg-brand-soft text-action">To approve</span>{% endblock %}
{% block content %}…{% endblock %}
```

Sidebar links point to URL names of the `dashboard` namespace: `dashboard:home` (J10), `dashboard:request-detail` (J11, keeps "Dashboard" active), `dashboard:registry` (J14), `dashboard:tools` (J9). A link whose URL name does not exist yet is shown greyed out.

## Page transitions

Moving from one page to another never shows a blank page:

- `hx-boost` on `<body>` turns links and forms into htmx requests: the new page is swapped in place, without a full reload, and the URL and the back button work as usual.
- Each swap runs inside a [View Transition](https://developer.mozilla.org/docs/Web/API/View_Transition_API): the sidebar stays still, the active menu pill slides to its new item, and the content fades in with a slight rise.
- Full page loads between two NEMI pages (a redirect after sign-in, for example) use the same animation through cross-document view transitions, in browsers that support them.
- The page background is set on `<html>`, so even a browser without these features never flashes white.
- A thin progress bar appears at the top when a page takes more than 150 ms.
- `prefers-reduced-motion` turns every animation off.

htmx is configured in `base.html`. `historyCacheSize` is 0: htmx does not copy visited pages, which can hold personal data, into the browser's `localStorage`.

## Privacy of the assets

Fonts and scripts are served by NEMI itself: no request to Google Fonts or a CDN, so a visitor's IP address never reaches a third party.

Inter is distributed under the SIL Open Font License 1.1 (`app/static/fonts/LICENSE-Inter.txt`). htmx 2.0.11 (`app/static/js/vendor/htmx.min.js`, from the `htmx.org` npm package) is distributed under the Zero-Clause BSD license.

## Known limits

- **Sign-in is not throttled.** Repeated wrong passwords are not slowed down or locked out. Fine for the demo; add a limit (per account and per IP) before real use.
- **The tools settings are not read by the flows yet.** Pausing a tool or switching it to simulated mode on `/tools/` is saved and shown, but n8n does not ask for it: searches and deletions go on in every connected tool.

