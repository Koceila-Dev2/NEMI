# Market study

NEMI automates GDPR erasure requests (Article 17) for B2C small and mid-sized companies with no technical team: an agent qualifies the request, the DPO approves in one click, and NEMI deletes the data in the customer's tools, checks that nothing is left and stores a timestamped proof.

This folder answers the business questions behind the product: **who the competitors are (DATA-01), how many companies could pay for NEMI (DATA-02), and at what price (DATA-03)**. It feeds the manifesto, the slides and the demo video.

## Key figures

| Question | Answer | Details |
| --- | --- | --- |
| Does anyone already do what NEMI does? | No European SME-focused competitor executes deletion. DataGrail does, but for large US accounts (median contract 45,191 EUR a year). | DATA-01 |
| Are the competitors profitable? | No: the four French companies with recent accounts all report a loss and live on funding (Didomi raised 72 M EUR, Dastra 4.3 M EUR). | DATA-01 |
| How many target companies in France? | 59,478 with 10 to 49 employees and 12,935 with 50 to 249, in B2C-like NAF codes (Sirene, 2026-12-16). | DATA-02 |
| How big is the market? | TAM of 213 to 357 M EUR a year for 10 to 49 employees (Starter or Business), 78 M EUR for 50 to 249. Central SAM (5 %): 17.8 M EUR and 3.9 M EUR. | DATA-02 |
| And in Europe? | At least 334,237 companies with 10 to 49 employees in the EU27 (Eurostat 2023): a TAM of at least 2 bn EUR a year at the Business price. | DATA-02 |
| What price? | Starter 299 EUR a month (25 requests, 2 connectors), Business 500 EUR a month (100 requests, 5 connectors), Enterprise on quote. | DATA-03 |
| Is it worth it for the customer? | At 10 requests a week, Business saves about 3,685 EUR a year (217 hours freed). It pays off from 6.2 requests a week. | DATA-03 |
| When is NEMI profitable? | 21 Business customers cover the fixed costs. With 15, 22 and 40 new customers a year, the result turns positive in year two. | DATA-03 |

![TAM, SAM and SOM in France](outputs/figures/02_tam_sam_som_fr.png)

## Shared assumptions

These are team assumptions, not data. They must be checked in customer interviews.

| Assumption | Value | Used in |
| --- | --- | --- |
| Target customer | B2C SME without a technical team; persona: the CMO of a beauty brand | All |
| Request volume | 10 erasure requests a week, about 43 a month, 520 a year | DATA-02, DATA-03 |
| Manual handling time | 30 minutes per request | DATA-02, DATA-03 |
| Time left with NEMI | 5 minutes per request (DPO review) | DATA-02, DATA-03 |
| Hourly labour cost | 44.70 EUR (INSEE 2025), so 22.35 EUR per request | DATA-02, DATA-03 |
| Main plan | Business; Starter is the prudent scenario for 10 to 49 employees | DATA-02, DATA-03 |
| Serviceable share of the market (SAM) | 2 %, 5 % (central) or 10 % | DATA-02 |
| Customers signed in year one (SOM) | 10, 15 (central) or 100 | DATA-02, DATA-03 |
| Currency | Euros; US dollars converted at 1 EUR = 1.0865 USD (Banque de France, 2026-12-07) | All |

## Contents

| # | Study | Note | Notebook | Data and figures |
| --- | --- | --- | --- | --- |
| 01 | Competitor benchmark and company accounts | `docs/DATA-01.md` | `notebooks/01_benchmark_pappers.ipynb` | `competitors.csv`, `competitor_financials.csv`, `us_competitors_eur.csv`; `01_net_income_fr.png`, `01_funding_eu.png` |
| 02 | Market size (TAM, SAM, SOM) and prospects | `docs/DATA-02.md` | `notebooks/02_market_size_sirene.ipynb` | `naf_target_codes.csv`, `sirene_counts.csv`, `eurostat_sbs_2023.csv`, `market_size_fr.csv`, `prospects_beauty_sample.csv`; `02_tam_sam_som_fr.png` |
| 03 | Pricing, customer ROI and business model | `docs/DATA-03.md` | `notebooks/03_pricing_roi.ipynb` (template only: the calculations are laid out in the note) | — |

```text
market-study/
  data/raw/          raw API responses and Pappers cache (not committed)
  data/processed/    sourced tables read by the notebooks
  docs/              one note per study: question, sources, method, results, limits
  notebooks/         one notebook per study
  outputs/figures/   charts for the manifesto, the slides and the video
  src/               API clients: sirene.py (free), pappers.py (paid, cached)
```

## Sources

- **Company register:** [API Recherche d'entreprises](https://recherche-entreprises.api.gouv.fr/docs/) (INSEE Sirene data), public and free, for every French count and the prospect sample.
- **Company accounts:** [Pappers](https://www.pappers.fr) for French competitors; funding announcements for German ones.
- **European counts:** [Eurostat structural business statistics](https://ec.europa.eu/eurostat/databrowser/view/sbs_sc_ovw/default/table), 2023.
- **Prices:** vendor price pages, [Vendr](https://www.vendr.com) for contracts actually paid to US vendors, and a public tender won by Dastra.
- **Costs:** [INSEE hourly labour cost 2025](https://www.insee.fr/fr/statistiques/9036065), Mistral, n8n and hosting price pages.

Each note lists its sources in full, and each row of the data tables cites its own URL.

## Reproduce the results

```bash
cd market-study
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # only needed for Pappers
jupyter lab
```

Run the notebooks from the `notebooks/` folder. By default they read the sourced tables in `data/processed/` and make no paid call:

- `REFRESH_SIRENE = True` in notebook 02 collects the counts again from the free API (about 400 calls, a few minutes).
- `BUILD_PROSPECTS = True` rebuilds the prospect sample from the same free API.
- `USE_PAPPERS_API = True` in notebooks 01 and 02 calls the paid Pappers API. Agree on it with the team first: each company costs credits. Responses are cached in `data/raw/pappers/`, so a company is never paid for twice.

On Windows, if Python rejects the API's certificate (`CERTIFICATE_VERIFY_FAILED`), run `pip install truststore`, then `import truststore; truststore.inject_into_ssl()` at the top of the notebook.

## Personal data

The study only collects company-level data. Officers and beneficial owners are never requested from the APIs, and they are dropped from any Pappers response before it is cached. The prospect sample leaves out sole proprietorships, whose name is a person's name, and companies that opted out of the commercial use of their data.

## Limits

- **B2C is approximated** by NAF codes: each family mixes companies that sell to consumers and to businesses.
- **Counts are a floor:** Sirene companies without a headcount band are not counted, and bands can be several years old.
- **The SAM share, year-one customers, request volume and handling times are assumptions** with no source yet. Customer interviews and a pilot must confirm them.
- **Most French competitors file confidential accounts**, so profitability is judged on net income. German figures come from press releases.
- **Paid market reports** disagree by a factor of two on the size of the European privacy software market: their figures are orders of magnitude only.
- **Notebook 03** is still a template: DATA-03's figures are computed in the note, not yet in code.

## Working rules

- Run `git pull` before you start and before every push.
- Clear all notebook outputs before committing.
- Never commit `.env` or an API key.
- Commits follow Conventional Commits, in English: `docs(market): add competitor list`.
