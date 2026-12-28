# Paardarshi · Phase 3

Start with the [README](README.md). The website uses real snapshots. Risk indicators are not proof of corruption.

## Walkthrough

- Open [2020_APGC_17025_1](http://127.0.0.1:3000/?view=tender&id=AS-2020_APGC_17025_1). Two of three bids met the disqualification rule. Expand the receipts for bid statuses and the five corrigendum rows. Financial and award-stage rejections are excluded. Multiple winners cannot be tested against a single-winner rule.
- [Price comparisons](http://127.0.0.1:3000/?view=prices) plots one page at a time against a fixed statewide award/estimate distribution, including the target when eligible. The upper fence uses inclusive quartiles. A filter changes the displayed records only. Estimates with missing currency are assumed INR. Ratios above 10× and non-INR awards are excluded. This is a total-value screen and cannot establish a per-unit overpayment or cost overrun.
- [Buyers and vendors](http://127.0.0.1:3000/?view=entities) groups identified INR awards by buyer, year and supplier. Select a name and expand a relationship to inspect the denominator and linked tenders. [Name review](http://127.0.0.1:3000/?view=review) exposes organisation matching explanations without editing the imported snapshot.
- GET /api/prices, /api/entities and /api/review support these pages. All six tender checks are available through the existing filter and receipt endpoints. See [coverage](docs/data-coverage.md) for exact denominators.

## Public GeM evidence

One [GeM result](https://bidplus.gem.gov.in/bidding/bid/getBidResultView/4998953) was reviewed on 28 December 2026 after checking the public robots file and website policies. Only non-personal fields were transcribed to config/gem.json. Bid start 7 July 2023 15:13 through 17 July 16:00 gives 10 completed days. Seven participation entries were counted. The registration refers to CCTV equipment with quantity 46, without verified uniform specifications. It contributes to the descriptive competition comparison only. One result cannot establish a portal-wide baseline.

Exact copier-paper search responses ended prematurely. The broader search included unrelated bundles. No set of comparable GeM quotes was verified. The optional PowerShell search helper depends on the public form and is not required at runtime. Do not use it if access terms change or a challenge appears.

For additional reviewed results preserve ref, public url, captured timestamp, item, quantity, bidders, start and end. Only mark single_item true for verified single products with positive INR l1 totals, currency INR and matching spec, unit, region, year and tax. Never include contact or individual details. The separate unit rule uses L1 total divided by quantity and requires five other comparable bids between half and double the quantity, excluding the target. L1 is a quote. No real unit-price outlier is claimed. Synthetic cases exist only in tests.

## Reproduction and limits

The amendment index records CSV row groups by normalised title/type without storing free text. Of 39,411 raw Assam files, 16,740 had the title field. Missing columns count as unavailable. Identical title/type pairs could mask separate events. The upgrade command was tested against the existing ZIP. A full destructive reimport was not run.

Full pytest run passed 95 tests with one Starlette test-client deprecation warning. The three Phase 3 tests passed again after coverage regeneration. Next.js production build passed. The browser walkthrough covered the example tender, vendor directory, name queue, prices, exclusion list and overview. Local run.py served both processes. No public deployment. Phase 4 covers RTI export and submission preparation. The optional co-bidding graph follows the core pages and export.
