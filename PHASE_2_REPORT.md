# Paardarshi · Phase 2

The [overview](http://127.0.0.1:3000/) covers 46,608 tenders from Assam and Himachal Pradesh. At the default settings 28,102 have at least one indicator, including buyer-year context. Risk indicators are not proof of corruption.

## Local walkthrough

1. Follow [setup and startup](README.md#run-the-application). Open [Explorer](http://127.0.0.1:3000/?view=tenders) and search for 2022_DoWR_24682_3. Filters apply on Search. The default order counts triggered checks, then favours newer publication dates.
2. Open the [Brahmaputra flood repair](http://127.0.0.1:3000/?view=tender&id=AS-2022_DoWR_24682_3). Review five completed days and one bidder. Compare the processed count with the raw bid list. Flood damage is important context.
3. Change Days below to 5 and recalculate. Only single bid remains. Settings are in the URL. Navigation from the sidebar returns to defaults.
4. Inspect [a Himachal tender](http://127.0.0.1:3000/?view=tender&id=HP-2018_HIMUD_25303_1). The publisher attributes tender and award data to hptenders.gov.in and CPPP respectively. This is a publisher-provided link, not an independent portal match. Disable the limited-to-open assumption and examine the single-bid eligibility reason.
5. Filter by vendor concentration and expand the contributing award links. The top vendor's share applies to the buyer-year and need not identify the current winner. See [source quality](http://127.0.0.1:3000/?view=data-quality) for transformations and matching examples.

## API and verification

[Interactive API](http://127.0.0.1:8000/docs) exposes GET /api/health, /api/overview, /api/tenders, /api/tenders/{tid}, its /flags, /evidence and /timeline subresources, /api/vendors, /api/buyers, /api/filters and /api/data-quality. Use the source-prefixed ID. days, share and mapped control screening.

- python -m pytest -q passed 92 tests including seven snapshot integration checks. One warning concerns Starlette's deprecated httpx test client adapter.
- python -m pipeline.verify reported 4,818 names checked, zero possible matches and zero broken references. Automated masking cannot guarantee that every free-text reference is removed.
- python -m pipeline.trace matched [three original records](docs/verification.md#phase-2-receipt-checks).
- npm run build in web passed compilation, TypeScript and static generation. Separate uvicorn and npm start processes served ports 8000 and 3000. Browser checks covered overview, search, detail, threshold changes and data quality.

## Scope

Read-only local snapshot, with in-memory sorting and bounded caches. Reassess memory, concurrency and database-side pagination before public hosting. SQLite was tested locally. PostgreSQL and public deployment were not tested. No independent GeM unit-price data or final payment figures are available. Next work covers comparable price data, remaining indicators, vendor analysis and RTI export. No external publication was performed.
