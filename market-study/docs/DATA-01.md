# DATA-01: Competitor benchmark

Status: done (figures collected on 2026-12-15). Notebook: `notebooks/01_benchmark_pappers.ipynb`.

## Question

Who already handles GDPR erasure requests for European SMEs, how big are they, and do they make money?

Acceptance criteria:

| Criterion | Status |
| --- | --- |
| 5 to 10 direct and indirect competitors | Done: 9 European competitors, plus DataGrail as a direct competitor outside the segment |
| Recent accounts from Pappers: revenue when published, otherwise net income and funding; headcount | Done: net income, headcount and funding found; revenue published for Witik and Axeptio only |
| Comparison of features, targets and public prices | Done: see `competitors.csv`, and DATA-03 for prices |

## Sources

- [Pappers](https://www.pappers.fr) for French accounts (net income, revenue, headcount band, public tenders).
- Funding announcements for German companies, which only file a short balance sheet.
- Vendor documentation and two comparisons for features: [Kertos DSAR software comparison](https://www.kertos.io/en/compliance-hub/dsar-software) and [Hackceleration GDPR software for SMEs](https://hackceleration.com/fr/labs/meilleur/logiciel-conformite-rgpd-pme).
- [Vendr](https://www.vendr.com) for prices actually paid to US vendors.

Every row of the data files cites its own source URL.

## Method

1. A competitor is **direct** if it handles data subject requests (access, erasure). It is **indirect** if it covers general GDPR compliance or cookie consent without handling requests. The segment is European SMEs and mid-sized companies: a direct competitor that targets large accounts is listed as **outside the segment**.
2. Scope: France and Europe. The US market is an appendix, with every amount in euros (1 EUR = 1.0865 USD, Banque de France, 2026-12-07).
3. The "margins" criterion was rephrased on 2026-12-15: revenue when published, otherwise net income and funding raised. Most French companies file their accounts as confidential.
4. The notebook reads the collected figures from `data/processed/`. With `USE_PAPPERS_API = True` and a key in `.env`, it refreshes the French companies from the Pappers API. Responses are cached in `data/raw/pappers/` (not committed), so each company is paid for once. Sections that name people (officers, beneficial owners) are dropped before caching.

## Data

| File | Content |
| --- | --- |
| `data/processed/competitors.csv` | 9 European competitors and DataGrail: country, scope, type, what they do, public price |
| `data/processed/competitor_financials.csv` | Accounts, headcount band, funding and customers, with sources |
| `data/processed/us_competitors_eur.csv` | Appendix: US players that execute deletion, funding and contract prices in euros |
| `outputs/figures/01_net_income_fr.png` | Latest net income of the French competitors |
| `outputs/figures/01_funding_eu.png` | Latest funding round of the European competitors |

## Results

**Competitors.** France: Dastra, Witik (direct); Didomi, Axeptio, Dipeeo (indirect). Europe adds Kertos, secjur (direct); heyData, DataGuard (indirect), all German. Didomi's price is on quote; it sells consent management, which is not comparable to executing deletion.

**DataGrail, direct competitor outside the segment.** DataGrail is the closest product to NEMI: its connectors find and delete data through the APIs of compatible applications ([deletion docs](https://docs.datagrail.io/docs/request-manager/request-processing/privacy-right/deletion/)). The customer can turn off prior validation with Zero-Click Deletion, whereas NEMI never deletes without the DPO's click. Systems without an integration go through a manual Direct Contact workflow ([Direct Contact docs](https://docs.datagrail.io/docs/integrations/direct-contact/overview/)). It targets large, mostly American accounts: the median contract paid by Vendr customers is 45,191 EUR a year.

**Accounts and funding.**

| Company | Latest accounts | Revenue | Net income | Headcount | Funding and customers |
| --- | --- | --- | --- | --- | --- |
| Dastra (888 411 741) | 2025 | Confidential | -274 k EUR (2025), -218 k EUR (2024) | 10-19 (2022) | 4.3 M EUR (May 2025); 5,000+ organisations |
| Didomi (831 722 756) | 2025 | Confidential; below 12 M EUR in 2022 | -1.94 M EUR (2025), -2.52 M EUR (2024) | 50-99 (2022) | 72 M EUR (April 2025); 1,500+ customers |
| Axeptio, via Agilitation (821 947 009) | 2022 | 792 k EUR (2021) | -1.35 M EUR (2022) | 20-49 (2023) | Not found |
| Dipeeo (897 692 315) | 2025 | Confidential | -437 k EUR (2025), -114 k EUR (2024) | 10-19 (2022) | Not found |
| Witik (844 516 245) | 2019, none filed since | 828 k EUR (2019) | +494 EUR (2019) | 10-19 (2024) | Not found |
| heyData | Not published | Not published | Not published | Not published | 16.5 M USD (January 2026); 2,500+ customers |
| Kertos | Not published | Not published | Not published | Not published | 14 M EUR (September 2025) |
| DataGuard | Not published | Not published | Not published | About 250 (2022) | 61 M EUR (September 2022); 3,000+ customers |

**Real price benchmark.** Dastra won a public tender of 35,645 EUR over 3 years for its "Privacy Pro" plan, notified on 2026-12-10 by the GHT de l'Artois (Lens hospital group): about 11,900 EUR a year for a hospital group (Pappers, "Appel d'offres gagné" section).

**US appendix.** OneTrust (920+ M EUR raised), Transcend (about 83 M EUR) and DataGrail (36+ M EUR) do execute deletion, but median contracts paid by Vendr customers range from 10,549 EUR (OneTrust) to 81,965 EUR (Transcend) a year.

**Key findings.**

- No European SME-focused competitor executes deletion in the customer's systems after validation, as NEMI does.
- The four French companies with recent accounts (2022 to 2025) all report a loss and live on funding rounds: the market is funded but not yet profitable.
- The players that do execute deletion, led by DataGrail, are American and priced for large accounts.

## Assumptions

- The latest funding round stands for company size when accounts are not published.
- A headcount band is the latest one Pappers shows, which can be several years old.
- The Axeptio brand belongs to Agilitation (trademark FR4421465, shown on its Pappers page).

## Limits

- Revenue is confidential for most French companies, so profitability is judged on net income.
- German figures come from press releases, not audited accounts. secjur was not looked up.
- Kertos advertises deletion in connected systems: this claim comes from its own marketing and was not tested.
- Pappers rate-limits its website after a few pages ("Just a moment..."): bulk collection needs the paid API.
- Dastra opted out of the use of its data for prospecting on Pappers. Any prospect list (DATA-02) must exclude companies that opted out.
