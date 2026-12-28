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
