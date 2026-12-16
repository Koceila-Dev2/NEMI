# DATA-02: Market size

Status: first version (Sirene counts collected on 2026-12-16). Notebook: `notebooks/02_market_size_sirene.ipynb`.

## Question

How many French companies could pay for NEMI, and how much money does that represent per year?
The target size is not settled yet, so both segments are computed: **10 to 49 employees** and **50 to 249 employees**.

## Sources

- [API Recherche d'entreprises](https://recherche-entreprises.api.gouv.fr/docs/): INSEE Sirene data, public, no key, about 7 requests per second. Used for every French count and for the prospect sample.
- Headcount band codes checked on 2026-12-16 in the API's [label file](https://github.com/annuaire-entreprises-data-gouv-fr/search-api/blob/main/app/labels/tranches-effectifs.json): `11` = 10-19, `12` = 20-49, `21` = 50-99, `22` = 100-199, `31` = 200-249. The codes noted earlier (11 and 12 for 10-49) were right.
- NAF labels from the API's [NAF code file](https://github.com/annuaire-entreprises-data-gouv-fr/search-api/blob/main/app/labels/codes-NAF.json) (NAF rev. 2).
- [Eurostat structural business statistics](https://ec.europa.eu/eurostat/databrowser/view/sbs_sc_ovw/default/table) 2023 (`sbs_sc_ovw`, ENT_NR), for the cross-check and the EU27 figure. One source URL per row in `eurostat_sbs_2023.csv`.
- [INSEE Focus n°372](https://www.insee.fr/fr/statistiques/8675639): 163,992 SMEs excluding micro-enterprises in France in 2023, 42,768 of them in trade. Order-of-magnitude check.
- Prices: DATA-03 grid, Starter 299 EUR per month and Business 500 EUR per month.

## Method

1. **B2C approximation by NAF code** (team choice, no external source). Five families: retail (G47, including e-commerce 47.91), accommodation (I55), food service (I56), personal services (S96) and private education (P85). Beauty brands are added for the CMO persona (a beauty brand): 20.42Z (perfume and toiletries manufacturing) and 46.45Z (wholesale of beauty products). Beauty retail (47.75Z) and beauty care (96.02B) are already in G47 and S96. In total, 82 NAF subclasses are listed in `naf_target_codes.csv`.
2. **Counts.** For each subclass and each headcount band, the notebook counts active legal units (`etat_administratif=A`). The API never reports more than 10,000 results: every count is below this cap, and the code raises an error if one reaches it.
3. **Mostly-B2B codes** are flagged and removed in a sensitivity view: contract catering (56.29A), adult continuing training (85.59A), wholesale laundry (96.01A) and beauty wholesale (46.45Z).
4. **TAM, SAM, SOM.**
   - TAM = number of companies x annual price of the plan matching their size.
   - SAM = TAM x the share of companies with enough requests for NEMI to pay off.
   - SOM = customers signed in year one, split between the two segments in proportion to their size.
5. **Prospect sample.** 50 beauty companies (20.42Z, 46.45Z, 47.75Z) with 10 to 249 employees, ranked by their latest revenue in the same free API.

## Assumptions

Every item below is a **team assumption, not data**, to be checked in customer interviews:

| Assumption | Value |
| --- | --- |
| Plan by segment | 10-49 employees: Starter (3,588 EUR per year); 50-249: Business (6,000 EUR per year) |
| Share of companies for which NEMI pays off (SAM) | 2 % (prudent), 5 % (central), 10 % (optimistic) |
| Customers signed in year one (SOM) | 10, 30 or 100 |
| Request volume | 10 erasure requests per week |
| Manual cost of a request | 15.38 EUR (DATA-03 assumption: 8,000 EUR per year for 10 requests per week) |

## Results

**Number of target companies in France** (active legal units, Sirene, 2026-12-16):

| Family | 10-49 employees | 50-249 employees |
| --- | --- | --- |
| Retail (G47) | 21,351 | 3,026 |
| Food service (I56) | 20,297 | 1,395 |
| Education (P85) | 9,432 | 7,554 |
| Accommodation (I55) | 5,552 | 646 |
| Personal services (S96) | 2,446 | 185 |
| Beauty brands (20.42Z, 46.45Z) | 400 | 129 |
| **Total** | **59,478** | **12,935** |

Focus views: 57,538 and 12,482 companies without the mostly-B2B codes; 1,003 and 161 beauty companies (20.42Z, 46.45Z, 47.75Z, 96.02B); 509 and 131 e-commerce companies (47.91).

**Market in France** (`market_size_fr.csv`):

| | 10-49 employees (Starter) | 50-249 employees (Business) |
| --- | --- | --- |
| TAM | 59,478 companies, 213.4 M EUR per year | 12,935 companies, 77.6 M EUR per year |
| SAM prudent (2 %) | 1,190 companies, 4.3 M EUR | 259 companies, 1.6 M EUR |
| SAM central (5 %) | 2,974 companies, 10.7 M EUR | 647 companies, 3.9 M EUR |
| SAM optimistic (10 %) | 5,948 companies, 21.3 M EUR | 1,294 companies, 7.8 M EUR |
| SOM year 1 (10 / 30 / 100 customers in total) | 8 / 25 / 82 customers: 29 / 90 / 294 k EUR | 2 / 5 / 18 customers: 12 / 30 / 108 k EUR |

Both segments together: TAM of about 291 M EUR per year and a central SAM of about 14.6 M EUR per year.
Figure for the video: `outputs/figures/02_tam_sam_som_fr.png`.

**Europe.** Eurostat counts at least 334,237 enterprises with 10 to 49 employees in the EU27 for the five families (2023). At the Starter price, that is a TAM of at least 1,199 M EUR per year. Eurostat was not queried for 50-249 employees.

**Cross-check with Eurostat (France, 10-49 employees, five families).** Sirene gives 59,078 legal units against 40,088 Eurostat enterprises. The gap is expected: an Eurostat enterprise can group several legal units. It is largest in education (9,432 against 2,118), where Sirene includes private schools and training bodies that Eurostat's business statistics cover only in part.

**Break-even for the customer.** At 15.38 EUR per request handled manually, the Starter plan pays off from 233 requests a year (4.5 per week) and the Business plan from 390 requests a year (7.5 per week). At the 10 requests per week retained, both plans pay off.

**Prospect sample.** `prospects_beauty_sample.csv` lists 50 beauty companies with their SIREN, NAF code, headcount band, department and latest revenue. It keeps only company-level fields: no officer names, no sole proprietorships, and companies that opted out of commercial use of their data are excluded.

**Pappers.** Enriching 20 prospects with Pappers accounts would cost about 45 credits. The code is ready in the notebook but off by default (`USE_PAPPERS_API = False`): no credit has been spent.

## Limits

- NAF codes only approximate B2C: each family mixes companies that sell to consumers and to businesses.
- Sirene headcount bands are declared for a given year, sometimes several years old. Companies without a headcount band are not counted, so the totals are a floor.
- Sirene counts legal units, not groups: a group with several companies is counted several times.
- Some companies are under partial publication ("diffusion partielle"). They are still counted, but some of their fields are hidden.
- The SAM shares, year-one customers, plan by segment and request volume are assumptions without a source.
- The EU27 figure is a minimum (confidential Eurostat cells) and only covers 10 to 49 employees.
- Revenue in the prospect sample is the latest year the API shows, which can be several years old (2019 for some companies).
