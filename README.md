# Paardarshi

**Every flag comes with a receipt.** Paardarshi turns messy public tender records from Assam and Himachal Pradesh into findings anyone can check. Each red flag shows its formula, threshold, values, and the source file and row behind it.

Built for Incursion 2027, Glass Wall track, problem statement GW-1.

> Red flags are reasons to look closer. **They are not proof of corruption.** A tender with no flags is shown as "No defined risk indicators triggered", which does not mean it is clean.

**Round 2 · local demo** — Search 46,608 tenders, open six screening receipts, inspect buyer and vendor histories, trace shared bids and export a cited brief or an editable RTI draft. The app does not file requests. No public deployment has been created.

[Project details](docs/project-details.md) · [Recording script](docs/demo-script.md) · [Video transcript](docs/demo-transcript.txt) · [Captions](docs/Paardarshi.srt) · [Unstop details](docs/unstop.md) · [Deployment](docs/deployment.md) · [GeM limitations](PHASE_3_REPORT.md)

![Paardarshi showing annual tender volume, flagged tenders and Assam indicator rates](docs/screens/overview.jpg)

## Investigation tools

- **Ask Paardarshi** on Overview or Tender explorer translates short English requests into visible filters. Try `Assam road tenders above ₹5 crore with one bidder`. The amount applies to recorded INR awards. Use `buyer "health"` or `vendor "construction"` for name filters. Check the preview before running. Remaining words match as one phrase.
- **Purchase order prices** shows 18 selected [Indian Railway Board RS(WTA) orders](https://rb.indianrailways.gov.in/show-directorate/preview/3448) from 2023–26. To recheck numeric fields against the live table with Node 24, run `node web/verify-orders.mjs`. The static extract in `web/app/orders.ts` records the order identifier, date, item, quantity, supplier, unit rate and independent total. Supplier labels are shortened. INR orders marked GST extra include 18% in the arithmetic check. USD rows use nominal amounts, with tax treatment unspecified. Check order WT202469100021 against the original before use. The app excludes it because its total does not reconcile on this basis. These single-buyer histories are separate from imported quote benchmarks.
- **Price comparisons** accepts up to 250 tab-separated public quotes. Download the header template, fill one row per distinct tender and paste the cells. Use numeric INR L1 totals, positive quantities, four-digit years and public HTTP(S) URLs. Verify equivalent specifications, tax, delivery, buyer names and units yourself. The API computes each unit price with at least five other comparable quotes including another buyer. Item, specification, unit, region, tax and year must match and quantities must be within a factor of two. The upper fence is Q3 + 1.5 × (Q3 − Q1). This compares submitted quotes, not payments. The server processes pasted data without writing it to SQLite. The bundled GeM sample cannot establish a benchmark.
- **Co-bidding network** groups a selected Assam pair's shared tenders by buyer and shows recorded winners in award-date order. Undated records come last. Select a block to inspect the source tender. Recurrence alone cannot establish collusion.
- **Case & PDFs** reads text locally with PDF.js (20 MB, first 150 pages, first 150 matching passages). Check keyword matches against the original PDF. Scans need separate OCR. **Ask this PDF** ranks the first 500 overlapping page-bounded passages using [MiniLM](https://huggingface.co/Xenova/all-MiniLM-L6-v2) via Transformers.js in a browser worker. It returns up to four exact excerpts per question or one per topic above a 0.25 cosine similarity cutoff. A matching nearby amount, date or quantity adds 0.5 to ranking for supported questions. The displayed similarity is unadjusted. Try the [NIPHM GeM tender](https://niphm.gov.in/Tenders/Gem-Chemicals-bid.pdf) and ask “What is the minimum annual turnover required of the bidder?” Check the table on page 1 against the exemption clauses. This is retrieval, not generated advice. Saved matches include the question or topic and filename. Avoid sensitive information. To enable offline AI, run the model preparation command below with internet access before starting Next.js. It verifies the pinned assets and copies local WASM files. No API key is needed. Without these assets keyword extraction remains available.
- **Add to case** collects tender calculations, price comparisons, shared tenders, PDF excerpts and editable RTI drafts in session storage. Download the combined text file before closing the tab. Follow-up notes are included only when downloaded. Avoid personal data in saved drafts. Nothing is filed automatically.

Run `node --test web/analysis.test.mjs` with Node 24+ for question and excerpt checks. Run `python -m pytest -q` in the activated virtual environment after importing data to include snapshot tests.

## Explore the records

- On desktop, hover over a sidebar icon to see its destinations or click to keep the menu open. The arrow keys move between options and Escape closes the menu. Use **Expand sidebar** for the full list. On phones, open the menu at the top left.
- The chart starts with the eight most recent financial years in the snapshot. Choose **All years** for earlier records. Use **View data table** to open the records behind a count.
- Choose a state in **Risk indicators**, then select a rate to explore the related tenders. Vendor concentration uses buyer-years as its denominator. **Data quality** shows the evaluated and missing counts.
- Press `/` to search on desktop, or use the search icon on a phone. **More filters** includes source, buyer and vendor. **Back to explorer** keeps the search and page of a tender opened from results.
- Open **Screening rules** to change thresholds. Copy the URL to retain those choices. Use **Custom rules** and **Reset defaults** to restore the standard checks.

![A tender search with flags and evaluation coverage shown separately](docs/screens/explorer.jpg)

Open [the Assam flood repair tender](http://127.0.0.1:3000/?view=tender&id=AS-2022_DoWR_24682_3) after startup. Download brief saves standalone HTML including current settings. Printable view supports Print → Save as PDF. Prepare RTI draft creates editable text. Save edits before navigating away. Enter any applicant details privately after download.

![The five-day bidding window, its formula and the raw and normalised fields](docs/screens/receipt.jpg)

![The Assam co-bidding graph and matching list](docs/screens/network.jpg)

The [network](http://127.0.0.1:3000/?view=network) shows eight pairs per page with at least two shared tenders. Select an edge or use the adjacent keyboard-accessible list, then open a tender and compare both vendor codes in its bid statuses. Each pair counts once per tender. Missing vendor IDs are skipped. Repeated co-bidding is not evidence of collusion.

## Set up

Tested with Python 3.12 and Node.js 24. Allow space for npm packages and build output in addition to the data. Run from the paardarshi folder. Skip download and import if you already have the database.

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m pipeline.prepare
```

Mac or Linux:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m pipeline.prepare
```

The download is about 94 MB. If it stops, run it again and it continues where it left off. The database is written to `data/build/paardarshi.sqlite`. To use PostgreSQL instead, set `DATABASE_URL` and install a PostgreSQL driver.

`pipeline.prepare` runs download, build, verification and coverage. The build step **replaces every Paardarshi table** in the target database, so point `DATABASE_URL` at a database used only for this project.

## Upgrade an existing Phase 2 database

Run `.venv\Scripts\python -m pipeline.amendments` once on Windows or `.venv/bin/python -m pipeline.amendments` on macOS/Linux. This reads the ZIP in place and rebuilds the amendment row index without replacing any database table. New imports build it automatically. Run `python -m pipeline.coverage` in the same environment to refresh the coverage report.

## Run the application

Install and build once after setup, repeating the build after frontend changes.

```powershell
npm --prefix web ci
npm --prefix web run prepare-model
npm --prefix web run build
```

Start both servers on Windows with `.venv\Scripts\python run.py` or on macOS/Linux with `.venv/bin/python run.py`. Stop with Ctrl+C. Open [the app](http://127.0.0.1:3000) once both services are ready. Restart the API after reimporting because it caches a snapshot in memory. The local app works offline after setup. External source links require a connection.

For separate terminals on Windows, run these from the project directory, one per terminal.

```powershell
.venv\Scripts\python -m uvicorn api:app --host 127.0.0.1 --port 8000
npm --prefix web start
```

If the site reports a loading error, check [API health](http://127.0.0.1:8000/api/health), the imported database and whether another process owns either port. Run only one copy. For development use `npm --prefix web run dev` in place of start.

## Check it yourself

| Command | What it does |
|---|---|
| `python -m pytest` | Runs the tests |
| `python -m pipeline.coverage` | Rewrites [docs/data-coverage.md](docs/data-coverage.md) with the real counts |
| `python -m pipeline.trace --sample 1500` | Compares 1,500 random tenders with their raw files |
| `python -m pipeline.verify` | Checks for leaked personal data and broken links between records |
| `python -m pipeline.trace AS-2022_DoWR_24682_3` | Re-reads one tender from the raw file and compares it with the database |

Results of the last full run are in [docs/verification.md](docs/verification.md).

## Data sources

The [GeM sample](config/gem.json) is a minimal public field extract from [one tender result](https://bidplus.gem.gov.in/bidding/bid/getBidResultView/4998953), credited to GeM. The mixed equipment example is excluded from unit prices. No bulk redistribution licence is assumed. See [method and limitations](PHASE_3_REPORT.md).

| Source | What we use it for | Licence |
|---|---|---|
| [Himachal Pradesh OCDS](https://data.open-contracting.org/en/publication/77) (nested JSON) | Tenders from hptenders.gov.in joined to awards from CPPP | CC BY 4.0 |
| [Assam OCDS](https://data.open-contracting.org/en/publication/131) (nested JSON) | OCIDs, stages and stated bidder counts | GODL-India |
| [Assam raw files](https://github.com/CivicDataLab/assam-tenders-data) (one CSV per tender) | Exact bidding dates, bidder lists, awards, corrigenda | ODbL |
| [Assam processed CSV](https://github.com/CivicDataLab/assam-tenders-data) | Filling gaps, and showing the repair of its corrupted rows | ODbL |

All data is real and public. There is no synthetic data in the database; made-up examples appear only in `tests/`. A database built from the Assam files is a derived database under ODbL and must be shared under the same licence, with credit to CivicDataLab.

## How the data is cleaned

- **Dates and amounts:** six date layouts and Indian comma amounts (7,49,99,615) are read by strict rules. Impossible values are rejected and logged, never guessed.
- **Assam repair:** in the processed CSV, about 9,100 tenders have bidder counts and publish dates that belong to other tenders. We rebuild both from the raw files by tender ID.
- **Buyers:** Himachal's Public Works Department types its office addresses about 360 ways. We match them to about 70 offices.
- **Vendors:** spellings are merged when they are the same after removing punctuation and forms such as "M/s" and "Pvt Ltd". Near matches merge only at 95% or more with safeguards; the rest are listed for review.
- **Every change** is stored with its raw value, cleaned value and reason.

## Personal data

Many vendors are individual contractors. Their names are replaced with neutral labels such as "Individual contractor HP-0042", and any name we cannot confirm as an organisation is treated the same way. Names are also removed from tender titles. Officials' names and contact details in the raw files are never read. The raw files and the private name list stay in `data/`, which Git ignores.

Name removal in free text is automatic and can miss unusual spellings, or remove an ordinary word by mistake. A firm that carries its owner's name is hidden only if that person also appears as an individual vendor.

## Known limits

- Neither state's data has genuine unit prices, so there is no unit-price check on it.
- No source has final payments, so cost overrun cannot be calculated.
- Himachal marks 3,788 of 3,791 tenders as "limited". We read this as open tendering and say so; see [config/methods.json](config/methods.json).
- 119 Himachal tenders list several different award amounts. We cannot tell which one won, so they are left out of award checks.
- Vendor matching uses names only. No source has a reliable vendor ID.

Thresholds are in [config/thresholds.json](config/thresholds.json).
