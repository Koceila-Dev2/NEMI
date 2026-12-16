# Market study

Research workspace for NEMI's business case: competitors, market size, pricing and ROI.
It feeds the manifesto and the demo video script.

## Scope

| # | Topic | Notebook | Notes | Owner |
| --- | --- | --- | --- | --- |
| 01 | Competitor benchmark (company accounts from Pappers) | `notebooks/01_benchmark_pappers.ipynb` | `docs/DATA-01.md` | Person 1 |
| 02 | Market size (INSEE Sirene data) | `notebooks/02_market_size_sirene.ipynb` | `docs/DATA-02.md` | Person 2 |
| 03 | Pricing and ROI | `notebooks/03_pricing_roi.ipynb` | `docs/DATA-03.md` | Person 3 |

Working assumptions shared by the three studies:

- Target customer: B2C small and medium-sized businesses without a technical team (example: a beauty brand).
- Volume: 10 erasure requests per week per customer.
- Manual handling time: 36 minutes per request (estimate, same base as the app's compliance counter).

## Layout

```text
market-study/
  data/raw/          source extracts, never edited by hand (not committed)
  data/processed/    cleaned tables used by the notebooks
  docs/              one methodology note per study (sources, assumptions, limits)
  notebooks/         one notebook per study
  outputs/figures/   charts exported for the manifesto and the video
  src/               shared API clients (Sirene, Pappers)
```

## Setup

```bash
cd market-study
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then fill in PAPPERS_API_KEY
jupyter lab
```

## Data sources

| Source | Access | Cost |
| --- | --- | --- |
| [API Recherche d'entreprises](https://recherche-entreprises.api.gouv.fr/docs/) (INSEE Sirene) | Public, no key, about 7 requests per second | Free |
| [Pappers API](https://www.pappers.fr/api/documentation) | `PAPPERS_API_KEY` in `.env` | Paid credits (about 45 budgeted): cache every response in `data/raw/` and never call the same company twice |

## Working rules

- Each person edits only their own notebook (`0N_*`) and note (`DATA-0N.md`).
- Run `git pull` before you start and before every push.
- Clear all notebook outputs before committing.
- Never commit `.env` or an API key.
- Commits follow Conventional Commits, in English: `docs(market): add competitor list`.
