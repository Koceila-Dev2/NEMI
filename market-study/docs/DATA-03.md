# DATA-03: Pricing strategy and business model

**Automating personal data erasure requests**
France · Micro, small and mid-sized companies · International competitive analysis · December 2026

## Executive summary

**We recommend running a pilot with SMEs that handle about ten requests a week and use software NEMI can already connect to.** In this segment, finding and deleting the data takes enough time to justify a subscription, as long as deployment stays simple.

At 520 requests a year, cutting human time from 30 to 5 minutes per request would free **217 hours a year**. At the Business price of 500 EUR excl. VAT per month, the value of that time would exceed the subscription cost by **3,685 EUR a year**. After a standard integration at 500 EUR, the economic gain would reach **3,185 EUR in the first year**. An intermediate integration, maintenance included, would push the same customer to **-515 EUR**.

For NEMI, break-even depends as much on the price actually paid as on the number of contracts. At the monthly Business price, **21 active customers** would cover the planned costs. With the 10 % annual discount, **24** would be needed.

These estimates rest on processing and cost assumptions. DATA-02 sizes the target: **59,478 French companies with 10 to 49 employees and 12,935 with 50 to 249** in B2C-like NAF codes, of which about 3,600 would be in the central serviceable market (5 %, assumption). How many of them actually meet the conditions below, and their willingness to pay, still have to be measured.

## 1. Which customers to target first?

An erasure request can force several teams to find a person's data in different tools, decide what must be kept and document what was done. NEMI plans to qualify the request with AI, then execute the deletions in compatible systems after mandatory human validation.

Three criteria decide which customers to approach first: the number of requests received each month, the time spent on each request, and the software the data is spread across.

| Profile observed at the prospect | Plan to consider | Decision criterion |
|---|---|---|
| About 5 requests a week, up to 2 standard connectors | Starter | Check monthly peaks and the set-up cost. |
| About 10 requests a week, 3 to 5 standard connectors | Business | Confirm the time saved on routine requests and on exceptions. |
| Specific software or many remaining manual steps | On quote | Price the development and maintenance before proposing a commitment. |

A prospect that already handles a request in 20 minutes has little potential for Business at 10 requests a week. Even with human time cut to 5 minutes, the value of the time saved would stay 189 EUR a year below the subscription price.

## 2. Competitive landscape and positioning

### Executing erasure already exists on the market

[DataGrail](https://docs.datagrail.io/docs/request-manager/request-processing/privacy-right/deletion/) is the closest point of comparison, and DATA-01 classifies it as a direct competitor outside the segment. Its connectors can find and delete data in compatible applications. The customer can turn off prior validation with *Zero-Click Deletion*. When a system has no suitable integration, a person steps in through the [*Direct Contact*](https://docs.datagrail.io/docs/integrations/direct-contact/overview/) workflow. DataGrail targets large, mostly American accounts: the median contract paid by Vendr customers is 45,191 EUR a year. **No European SME-focused competitor executes deletion** (DATA-01).

NEMI can position itself with SMEs that want to keep the decision in-house while delegating the technical execution. To convince them, a demo will have to show which software is covered, who authorises the deletion and how the team checks the result in each application.

### Plans and reference prices

Commitment terms and included features vary between vendors. Consent tools are shown as a benchmark for compliance budgets: their price says nothing about the cost of deleting data in the customer's software. Amounts in US dollars are converted at 1 EUR = 1.0865 USD (Banque de France, 2026-12-07), as in DATA-01.

| Vendor | Reference price | Scope / status |
|---|---|---|
| [Witik](https://www.witik.io/tarifs/rgpd/) | 240 EUR per month | Rights management; SME estimate, 36 months, annual payment |
| [OneTrust](https://www.onetrust.com/fr/pricing/) | On quote; median contract 10,549 EUR (Vendr, DATA-01) | Rights automation and erasure |
| [DataGrail](https://docs.datagrail.io/docs/request-manager/request-processing/privacy-right/deletion/) | Median 45,191 EUR per year (Vendr, DATA-01) | API deletion or human intervention |
| [Dastra](https://www.dastra.eu/en/pricing) | On quote; public tender of about 11,900 EUR per year (DATA-01) | Rights management |
| [Transcend](https://transcend.io/pricing) | On quote; median 81,965 EUR per year (Vendr, DATA-01) | Rights automation |
| [MineOS](https://mineos.ai/legal/portal-terms-of-service) | Unknown | Terms set in the order form |
| [Ketch](https://www.ketch.com/pricing) | From 459 EUR per month (499 USD) | Plus plan, annual; full erasure not priced |
| [Axeptio](https://www.axept.io/fr/tarifs) | From 90 EUR per year | Extra Small plan, consent |
| [Enzuzo](https://www.enzuzo.com/pricing) | 54 EUR per month (59 USD) | Pro plan, annual; execution not confirmed |
| Didomi | On quote | Consent and preferences, not comparable to technical erasure |

The Dastra figure comes from a public tender won for its "Privacy Pro" plan: 35,645 EUR over 3 years, notified on 2026-12-10 by the GHT de l'Artois, a hospital group (Pappers).

### What price gap can be justified?

[Witik](https://www.witik.io/tarifs/rgpd/) lists 240 EUR excl. VAT per month for an SME with one entity, a 36-month commitment and annual payment. At 299 EUR per month without an annual commitment, Starter costs 59 EUR more per month (+24.6 %). To make up for this gap at the hourly cost used here, NEMI would have to save **about 1 h 20 more per month** than Witik, before integration costs. With Starter's annual payment, the gap falls to 12.1 %.

Witik's price list does not say whether the price includes deletion in the source systems. To compare Business with competing offers, we recommend asking for quotes on a common basis of 520 requests a year and five identical connectors, separating deployment, subscription, maintenance and manual interventions.

## 3. Recommended pricing for the pilot

The subscription covers day-to-day use and standard support. Set-up is billed separately depending on the software to connect. Customer-specific changes have their own maintenance budget.

| Plan | Price excl. VAT per month | Proposed scope |
|---|---|---|
| Starter | 299 EUR | 25 requests a month, 2 standard connectors |
| Business | 500 EUR | 100 requests a month, 5 standard connectors |
| Enterprise | On quote | Custom volumes and integrations |

| Proposed terms | Starter | Business |
|---|---:|---:|
| Annual payment in advance with a 10 % discount | 3,229.20 EUR | 5,400 EUR |
| Monthly equivalent | 269.10 EUR | 450 EUR |
| Extra request | 10 EUR | 5 EUR |

The discount applies to the subscription only. Monthly quotas do not roll over. The customer gets an alert at 80 % and then at 100 % of the quota. Processing continues beyond the quota under the agreed terms. Each request counts once, including reminders, duplicates or technical retries.

**For the same features, Business becomes cheaper from 46 requests a month**, or 44 with annual payment. At 10 requests a week, the average of 43 requests a month sits just below these thresholds. For a company that uses two connectors, the spread of requests over the year can therefore change the choice of plan. DATA-02 uses Business as its main pricing scenario and Starter as the prudent one.

## 4. Return on investment for the customer

### Value of the time saved

The central scenario uses an hourly cost of 44.70 EUR, from [INSEE 2025 data](https://www.insee.fr/fr/statistiques/9036065) for companies with at least ten employees in the non-agricultural market sector, excluding household services. This average should be adjusted to the real cost of the teams involved, especially in micro-companies.

| Indicator for 520 requests a year | Manual handling | With Business |
|---|---:|---:|
| Human time per request | 30 min | 5 min |
| Time per year | 260 h | 43 h 20 |
| Labour cost | 11,622 EUR | 1,937 EUR |
| Subscription | — | 6,000 EUR |
| **Annual cost excl. integration and specific maintenance** | **11,622 EUR** | **7,937 EUR** |

The processing cost falls by 31.7 %, a 61.4 % return on the subscription. The gain is time the teams can spend on other tasks. Its effect on cash depends on the expenses the company can actually avoid.

### Effect of volume and request duration

Each request would free 25 minutes, worth 18.625 EUR. Over 52 weeks, the Business subscription would pay off from **323 requests a year**, about 6.2 a week. The simulations assume the monthly price without discount, excluding integration, specific maintenance and extra requests.

| Requests per week | Annual gain with Business |
|---:|---:|
| 1 | -5,031.50 EUR |
| 3 | -3,094.50 EUR |
| 5 | -1,157.50 EUR |
| 6 | -189 EUR |
| 7 | 779.50 EUR |
| 8 | 1,748 EUR |
| 10 | 3,685 EUR |
| 15 | 8,527.50 EUR |
| 20 | 13,370 EUR |

At five requests a week, **Starter would yield 1,254.50 EUR a year** under the same conditions. Requests concentrated in some months would reduce this gain because of extra-request fees.

| Scenario at 10 a week | Manual / remaining time | Annual gain |
|---|---|---|
| Prudent | 20 / 5 min | -189 EUR |
| Central | 30 / 5 min | 3,685 EUR |
| Complex | 60 / 10 min | 13,370 EUR |

### Deployment cost and payback period

At ten requests a week, a company can spend up to 3,685 EUR on set-up and specific maintenance before using up the first year's gain. The table shows the average weekly volume needed to cover these costs with Business.

| Integration | Set-up | Annual maintenance | Year-1 gain | Year-1 threshold | Threshold after | Payback |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 500 EUR | 0 EUR | 3,185 EUR | 6.71 | 6.20 | 1.6 months |
| Intermediate | 3,000 EUR | 1,200 EUR | -515 EUR | 10.53 | 7.43 | 14.5 months |
| Complex | 5,000 EUR | 2,400 EUR | -3,715 EUR | 13.84 | 8.67 | 46.7 months |

A complex integration would consume almost four years of gains at the volume studied. For this profile, we recommend limiting the first deployment to the applications that concentrate the most manual work.

## 5. NEMI's profitability

### Subscription break-even

Each Business contract billed 500 EUR a month contributes 410 EUR to fixed costs, after 90 EUR of direct costs. With fixed costs of 8,500 EUR a month, 21 contracts cover expenses and leave a result of only 110 EUR a month. The table shows three portfolio sizes with a constant customer count over twelve months.

| Active customers | Annual revenue | SaaS gross margin | Annual result |
|---|---|---|---|
| 10 | 60,000 EUR | 48 % | -52,800 EUR |
| 25 | 150,000 EUR | 68.4 % | 21,000 EUR |
| 50 | 300,000 EUR | 75.2 % | 144,000 EUR |

The share of customers choosing annual payment has a large effect on the result. At 25 Business customers, a general 10 % discount would bring the gross margin down to 64.9 % and the annual result from 21,000 EUR to **6,000 EUR**.

| Portfolio made of a single plan | Customers needed at the monthly price | Customers needed at the annual price |
|---|---:|---:|
| Starter | 41 | 48 |
| Business | 21 | 24 |

These thresholds assume the same direct costs for both plans. If fixed costs reached 12,000 EUR a month and direct costs 150 EUR per customer, 35 Business contracts at the monthly price would be needed to break even.

### Customer acquisition

With an annual sales and marketing budget of 24,000 EUR for 15 new customers, the acquisition cost would be 1,600 EUR per contract. The monthly contribution of 410 EUR would cover this amount in 3.9 months. A contract kept for three years would bring 14,760 EUR before shared costs. Actual retention remains to be measured.

## 6. Three-year outlook

In the scenario studied, **the annual result turns positive in year two and cumulative losses are absorbed in year three**. This path assumes signing 15 new customers in year one, then 22 and 40 in the following years. These are sales targets whose feasibility remains to be established. DATA-02 uses the same 15 customers as its central year-one SOM, about 0.4 % of the central serviceable market.

Acquisitions and churn are spread over the year. Each customer pays the monthly Business price, with no discount or extra requests. Set-up brings in 2,000 EUR on average for a cost of 1,200 EUR. The projection excludes specific maintenance. Amounts are in constant euros excl. VAT.

| Indicator | Year 1 | Year 2 | Year 3 |
|---|---|---|---|
| Customers at start | 0 | 15 | 35 |
| Acquisitions | 15 | 22 | 40 |
| Churn | 0 | 2 | 5 |
| Customers at end | 15 | 35 | 70 |
| Average customers | 7.5 | 25 | 52.5 |
| Subscription revenue | 45,000 | 150,000 | 315,000 |
| Integration revenue | 30,000 | 44,000 | 80,000 |
| Total revenue | 75,000 | 194,000 | 395,000 |
| ARR at year end | 90,000 | 210,000 | 420,000 |
| Per-customer costs | 8,100 | 27,000 | 56,700 |
| Integration costs | 18,000 | 26,400 | 48,000 |
| Infrastructure and licences | 20,400 | 24,000 | 36,000 |
| Gross margin | 28,500 | 116,600 | 254,300 |
| Other costs | 81,600 | 105,600 | 156,000 |
| Simplified result | -53,100 | 11,000 | 98,300 |
| Cumulative result | -53,100 | -42,100 | 56,200 |

Annual recurring revenue (ARR) is twelve months of subscription for the contracts active at year end. It reaches 420,000 EUR at the end of year three, while subscriptions generated 315,000 EUR during that year.

The 53,100 EUR loss planned for year one means a budget of **63,720 EUR with a 20 % reserve**. A monthly cash plan will have to include initial investments, VAT, payment delays and advance payments to determine the funding needed.

## 7. Priorities before the commercial launch

| Decision | Data to collect | Use |
|---|---|---|
| Choose the first segments | Monthly request history, software used and handling time in several SMEs | Estimate how many companies the offer pays off for (DATA-02 gives the total count). |
| Set the price | Competitor quotes on the same scope and prospects' reactions to a priced proposal | Check whether customers accept the full first-year price. |
| Define standard integrations | Deployment hours, incidents, retries and supervision time | Identify reusable connectors and isolate work on quote. |
| Confirm the margin | Written n8n licence terms, technical usage and support time | Recompute the break-even with actual costs. |

**The priority is to measure the time actually saved on a complete request.** The pilot will have to include simple and complex cases, check that deletion is effective on a test environment with fictitious data, and count manual interventions when errors occur. For each company, the review will compare the value of the hours saved with the full first-year bill.

## Appendix A: Processing assumptions

The durations below are the average human time expected on compatible systems. A zero means a step automated in the reference scenario. Exceptions may require manual handling.

| Task | Manual (min) | With NEMI (min) |
|---|---|---|
| Qualification | 3 | 0 |
| Identity check if needed | 3 | 2 |
| Search | 10 | 0 |
| Retention and validation | 5 | 3 |
| Erasure | 5 | 0 |
| Check | 2 | 0 |
| Reply and record | 2 | 0 |
| Total | 30 | 5 |

The [CNIL](https://www.cnil.fr/fr/comprendre-mes-droits/le-droit-leffacement-supprimer-vos-donnees-en-ligne) points out that some retention obligations can limit erasure, and that asking for proof of identity must be justified by a reasonable doubt.

| Manual time | Annual cost at 520 requests |
|---|---|
| 10 min | 3,874 EUR |
| 20 min | 7,748 EUR |
| 30 min | 11,622 EUR |
| 45 min | 17,433 EUR |
| 60 min | 23,244 EUR |

### Sensitivity to a manual budget of 8,000 EUR a year

For 520 requests, this budget means 15.38 EUR per request, or 20.65 minutes of work. If all of this spending disappeared, the Business subscription would leave a gain of 2,000 EUR and would pay off at 7.5 requests a week, at constant unit cost. **With five minutes of supervision per request, the gain falls to 63 EUR a year** after 1,937 EUR of remaining work. This gap explains why the study compares durations before and after automation.

## Appendix B: Cost construction

### Integration services

| Integration | Hours | Internal cost | Price excl. VAT |
|---|---|---|---|
| Standard | 6 | 300 EUR | 500 EUR |
| Simple | 12 | 600 EUR | 1,000 EUR |
| Intermediate | 36 | 1,800 EUR | 3,000 EUR |
| Complex | 60 | 3,000 EUR | 5,000 EUR |
| Advanced | 120 | 6,000 EUR | 10,000 EUR |

The price is based on an internal cost of 50 EUR an hour and a 40 % target gross margin. For a 36-hour integration, the budget covers the audit (4 h), data mapping (4 h), access (3 h), data search (6 h), erasure (8 h), tests (6 h), deployment (3 h) and training (2 h). Specific maintenance would be billed 100 EUR an hour, for a 50 % target margin.

### Monthly service costs

| Shared costs per month | Budget |
|---|---|
| Frontend (Vercel considered) | 25 EUR |
| Database and authentication (Supabase considered) | 30 EUR |
| Backend | 40 EUR |
| Monitoring, backups, email, DNS | 55 EUR |
| Contingency | 50 EUR |
| Total excluding licence | 200 EUR |
| Licence provision | 1,500 EUR |

| Monthly costs per customer | Budget |
|---|---|
| AI model | 5 EUR |
| Technical resources | 10 EUR |
| Support, standard maintenance, monitoring (1.5 h x 50 EUR) | 75 EUR |
| Total | 90 EUR |

The simulation with [Mistral Small 4](https://docs.mistral.ai/inference/pricing) assumes 10,000 input tokens and 3,000 output tokens per request. At 0.15 and 0.60 USD per million tokens (0.14 and 0.55 EUR), 520 requests would cost about 1.72 USD (1.58 EUR) a year. The monthly budget of 5 EUR per customer leaves room for usage variations. If the customer uses its own API key, the expense is part of its processing cost.

### Sensitivity to the n8n licence price

[Prices listed for annual billing](https://n8n.io/pricing/) range from 20 EUR a month for Starter to 50 EUR for Pro and 667 EUR for Business. The [Startup programme](https://n8n.io/pricing/startup-plan/) offers 333 EUR under conditions. Using n8n in the background and [providing its editor](https://n8n.io/oem/) fall under [separate terms](https://support.n8n.io/article/can-i-use-your-license-for-my-use-case). NEMI will need written confirmation of the rights that apply to its architecture and to its customers' credentials.

At five executions per request and 520 requests a year per customer, a portfolio of 10 to 50 customers would mean about 2,200 to 10,900 executions a month. The quote will have to specify the price of hosting, access, commitment and overage.

| Simulated monthly licence | Gross margin at 25 Business customers | Customers needed for overall break-even |
|---|---:|---:|
| 667 EUR | 75.1 % | 19 |
| 1,500 EUR | 68.4 % | 21 |
| 3,000 EUR | 56.4 % | 25 |
| 5,000 EUR | 40.4 % | 30 |

### Reference monthly fixed costs

| Monthly fixed costs | Budget |
|---|---|
| Infrastructure and licence | 1,700 EUR |
| Product development | 3,500 EUR |
| Sales | 1,500 EUR |
| Marketing | 500 EUR |
| Administration | 300 EUR |
| Legal and insurance | 300 EUR |
| Security and compliance | 500 EUR |
| Contingency | 200 EUR |
| Total | 8,500 EUR |

The infrastructure and licence line includes the 200 EUR of shared costs and the 1,500 EUR n8n provision. The subscription gross margin deducts these two lines and the direct costs per customer. The simplified result also includes the other fixed costs.

## Appendix C: Sources and references

### Labour cost and regulation

- [INSEE: hourly labour cost in 2025](https://www.insee.fr/fr/statistiques/9036065)
- [CNIL: right to erasure and identity checks](https://www.cnil.fr/fr/comprendre-mes-droits/le-droit-leffacement-supprimer-vos-donnees-en-ligne)

### Rights management and erasure automation

- [Witik: price list](https://www.witik.io/tarifs/)
- [Witik: GDPR prices for SMEs](https://www.witik.io/tarifs/rgpd/)
- [OneTrust: plans and prices](https://www.onetrust.com/fr/pricing/)
- [DataGrail: processing erasure requests](https://docs.datagrail.io/docs/request-manager/request-processing/privacy-right/deletion/)
- [DataGrail: human intervention through Direct Contact](https://docs.datagrail.io/docs/integrations/direct-contact/overview/)
- [Dastra: plans and prices](https://www.dastra.eu/en/pricing)
- [Transcend: plans and prices](https://transcend.io/pricing)
- [MineOS: contract terms](https://mineos.ai/legal/portal-terms-of-service)
- Vendr contract medians and the Dastra public tender: see DATA-01 and `data/processed/`.

### Compliance and consent tool prices

- [Ketch: prices](https://www.ketch.com/pricing)
- [Axeptio: consent prices](https://www.axept.io/fr/tarifs)
- [Enzuzo: prices](https://www.enzuzo.com/pricing)

### Technical costs and licences

- [Mistral AI: API pricing](https://docs.mistral.ai/inference/pricing)
- [n8n: plans and included volumes](https://n8n.io/pricing/)
- [n8n: Startup programme](https://n8n.io/pricing/startup-plan/)
- [n8n: choosing a licence](https://support.n8n.io/article/can-i-use-your-license-for-my-use-case)
- [n8n: editor embedding terms](https://n8n.io/oem/)

Public references were collected on 2026-12-16. Amounts in US dollars are converted at 1 EUR = 1.0865 USD (Banque de France, 2026-12-07). Durations, technical budgets and sales projections are working assumptions. The study has neither prototype measurements nor an Enterprise quote for n8n.
