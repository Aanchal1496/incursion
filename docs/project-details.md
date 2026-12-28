# Paardarshi | Public Procurement Integrity & Price-Anomaly Explorer

**Incursion 2027 · Glass Wall · GW-1**

Paardarshi helps citizens, reporters and auditors understand a government purchase and check the evidence behind a screening result. Users can search 46,608 tenders from Assam and Himachal Pradesh, follow a tender from publication to award, compare competition and spending, and prepare an information request. Risk indicators are not proof of corruption.

## What works

- Import and repair nested OCDS and tender-level CSV records. Retain raw field values where safe, file references and reasons for changes.
- Match organisations with spelling normalisation and contextual fuzzy matching. Mask individual suppliers. Leave uncertain matches separate in a read-only review queue.
- Explain short windows, single bids, buyer-year vendor concentration, unusual award-to-estimate ratios, rejection of competing bids and repeated amendments. Show formulas, evidence, base rates and missing inputs.
- Link Assam co-bidding pairs to the underlying tender IDs. Repeated participation alone cannot establish collusion.
- Download an offline HTML brief, print or save it to PDF, and edit an RTI request locally. No filing, login or payments.
- Compare award ratios across buyers. A separate L1 unit-price check requires five similar peers. No verified peer group is available. The one public GeM example supports a descriptive comparison of participation and bidding windows only.

## Architecture

```text
Assam OCDS + CivicDataLab CSV/ZIP     Himachal OCDS with publisher-linked CPPP awards
                  |                                  |
                  +--- Python validation, masking, RapidFuzz ---+
                                                               |
                                            SQLAlchemy / SQLite + amendment index
                                                               |
GeM public field extract ----------------> FastAPI screening and evidence
                                                               |
                                    Next.js / TypeScript / Tailwind / ECharts
                                                               |
                                  Explorer > tender > printable brief + local draft
```

Python 3.12 runs deterministic rules. The offline demo uses SQLite and a bounded in-process cache. Adding a state requires a new importer, source-qualified identifiers, field mapping, method assumptions, privacy tests and raw-record checks. For larger deployments, move indexed queries and grouped calculations into PostgreSQL, retain versioned snapshots and invalidate caches after each import. PostgreSQL has not been tested for this release.

See the [README](../README.md) for provenance and setup, [coverage report](data-coverage.md) for denominators, and [deployment notes](deployment.md) for the local-only release.
