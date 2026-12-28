# Paardarshi

**Every flag comes with a receipt.** Paardarshi turns messy public tender records from Assam and Himachal Pradesh into findings anyone can check. Each red flag shows its formula, threshold, values, and the source file and row behind it.

Built for Incursion 2027, Glass Wall track, problem statement GW-1.

> Red flags are reasons to look closer. **They are not proof of corruption.** A tender with no flags is shown as "No defined risk indicators triggered", which does not mean it is clean.

**Phase 3** includes six tender checks, award comparisons, buyer and vendor profiles, and a read-only organisation matching queue. See [the walkthrough and GeM limitations](PHASE_3_REPORT.md).

## Set up

Tested with Python 3.12 and Node.js 24. Allow space for npm packages and build output in addition to the data. Run from the paardarshi folder. Skip download and import if you already have the database.

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m pipeline.download
.venv\Scripts\python -X utf8 -m pipeline.build
```

Mac or Linux:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m pipeline.download
.venv/bin/python -m pipeline.build
```

The download is about 94 MB. If it stops, run it again and it continues where it left off. The database is written to `data/build/paardarshi.sqlite`. To use PostgreSQL instead, set `DATABASE_URL` and install a PostgreSQL driver.

`build` **replaces every Paardarshi table** in the target database, so point `DATABASE_URL` at a database used only for this project.

## Upgrade an existing Phase 2 database

Run `.venv\Scripts\python -m pipeline.amendments` once on Windows or `.venv/bin/python -m pipeline.amendments` on macOS/Linux. This reads the ZIP in place and rebuilds the amendment row index without replacing any database table. New imports build it automatically. Run `python -m pipeline.coverage` in the same environment to refresh the coverage report.

## Run the application

Install and build once after setup, repeating the build after frontend changes.

```powershell
npm --prefix web ci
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
