# Verification

Run on 28 December 2026 against the database built that day.

| Check | Command | Result |
|---|---|---|
| Unit tests | `python -m pytest` | 85 passed |
| Random trace to raw files | `python -m pipeline.trace --sample 1500` | 1,500 of 1,500 match |
| Personal data and broken links | `python -m pipeline.verify` | 0 possible leaks for 4,818 names, 0 orphan records |
| File integrity | `python -m pipeline.download` | Both large Assam files match the hashes published in their Git repository |

The trace re-reads the raw file with separate code and compares the bidding window, bidder count, estimate and award amount. For Assam it also counts bidders a different way: every distinct bid number anywhere in the file, not just in the bidder table.

The Himachal totals were also counted earlier from the publisher's separate Excel version: 3,791 tenders, 1,705 windows under 15 days and 128 single bids. The database gives the same three numbers.

## Three tenders traced by hand

| Tender | Raw file | Window | Bidders | Estimate (₹) | Award (₹) |
|---|---|---|---|---|---|
| `2022_DoWR_24682_3` | `final_2022_DoWR_24682_3.csv` | 5 days | 1 | 7,49,99,615 | 6,74,99,654.39 |
| `2022_GMC_28546_35` | `final_2022_GMC_28546_35.csv` | 5 days | 3 (processed CSV said 4) | 43,00,000 | none recorded |
| `2022_PCCF_28162_1` | `final_2022_PCCF_28162_1.csv` | 15 days | 1 (processed CSV said 5) | 5,00,000 | none recorded |

The first was urgent flood repair on the Brahmaputra. It triggers two flags and is a good example of why a flag is a reason to look, not proof.

## What this does not prove

- That the source files themselves are right. We check that we read them correctly.
- That every personal name is gone. The scan covers names of individual vendors in the files. A name in a title that belongs to nobody in the vendor list can remain, and a firm can carry its owner's name.
- That our checks match Cardinal's output. The rules follow Cardinal's published definitions, but Cardinal itself has not been run on this data.

## Phase 2 receipt checks

Compared the API and stored measurements with the source extracts on 28 December. Run from the repository root in the virtual environment.

```
python -m pipeline.trace AS-2022_DoWR_24682_3 HP-2018_HIMUD_25303_1 HP-2018_PWD_22672_1
```

All three returned match=true. The window uses completed days between submission timestamps. The displayed bidder count comes from the final list or numberOfTenderers.

| Reference | Raw evidence | Calculation | Award (INR) |
|---|---|---|---:|
| AS-2022_DoWR_24682_3 | Assam ZIP, concatinated_csvs/final_2022_DoWR_24682_3.csv, Bid Submission Start/End Date and Bid Number.1 | 7 Apr 2022 10:00 to 12 Apr 14:00 = 5 days 4 hours → 5. One distinct bid, replacing 5 in processed CSV row 30297. | 67,499,654.39 |
| HP-2018_HIMUD_25303_1 | himachal_ocds/full.jsonl.gz line 2021 | 12 Dec 2018 10:30 to 24 Dec 17:00 UTC = 12 days 6 hours 30 minutes → 12. One bidder. | 4,242,549.61 |
| HP-2018_PWD_22672_1 | himachal_ocds/full.jsonl.gz line 3026 | 1 Aug 2018 17:00 to 14 Aug 10:45 UTC = 12 days 17 hours 45 minutes → 12. One bidder. | 2,844,388 |

For both Himachal records the fields were tender.tenderPeriod.startDate and endDate, tender.numberOfTenderers and awards[0].value.amount. Both list durationInDays as 120, which is unsuitable for this calculation. All three windows are below 15 days. The Himachal single-bid check depends on the disclosed method mapping. At a 5-day threshold the Assam record's window no longer triggers because the comparison is strict.


## Phase 4 · 28 December 2026

- `python -m pytest -q --tb=short` returned 99 passed in 58.76 seconds, with a Starlette warning about its httpx test adapter. The export tests cover the draft, attachment, escaping, threshold changes, missing inputs, privacy and co-bid evidence.
- The privacy check scans the rendered brief, generated draft and representative JSON responses. Typed numeric totals and amounts are skipped for phone matching in JSON because ten-digit amounts can resemble phone numbers. All text fields remain in scope. This is sample coverage and does not guarantee perfect redaction.
- `python -m pipeline.trace AS-2022_DoWR_24682_3` independently matched 5 days, one bidder, INR 74,999,615 estimated and INR 67,499,654.39 awarded.
- `npm --prefix web run build` succeeded, including TypeScript checks. The browser displayed 46,608 tenders and 29,118 with at least one of the six active indicators at default settings. Four checks could be evaluated for the flood tender, two triggered. Both brief and draft download events fired.
- The graph listed 7,560 pairs sharing at least two Assam tenders. Independent SQL found 51 and 47 distinct shared tender IDs for the top two pairs. Selecting the second pair opened a list of 47. The bid evidence for 2021_APDCL_22792_1 contained both AS-V00188 and AS-V00195.
- The final dashboard screenshot confirms the annual bar chart renders. The local browser exercise did not submit an RTI, print to a physical device or publish anything.
- No Docker runtime was available for a Compose smoke test. Hosted services, public links and the video remain outside this local release.
- An isolated run of python -m pipeline.prepare from the four cached source files built 46,608 tenders and produced a byte-identical coverage report. No fresh network download was tested.
