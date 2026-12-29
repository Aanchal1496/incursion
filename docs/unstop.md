# Paardarshi

**Track** Glass Wall · Transparency · GW-1
**Project** Public Procurement Integrity & Price-Anomaly Explorer

## Short description

Paardarshi helps people investigate Indian government tenders. Search 46,608 records, inspect six explainable screening rules, follow shared bids and download the evidence behind a finding.

## Project description

How many suppliers competed for a ₹6.75 crore flood repair contract in Assam? A processed file showed five bidders. The original tender file showed one distinct bid. Paardarshi lets a citizen follow that correction back to its source, inspect the five-day bidding window and decide what questions to ask.

The prototype brings together public records from Assam and Himachal Pradesh. It normalises nested records, compares supplier names, records data repairs and displays missing evidence explicitly. Each screening receipt shows the calculation, threshold, supporting record fields and how frequently the indicator appears. Users can change screening settings, compare award values with estimates, inspect buyer and supplier histories and open the tenders behind recurring co-bids.

An offline evidence brief and editable Right to Information draft help users request documents without making allegations. Risk indicators are not proof of corruption. The app does not file requests or process payments.

## Technology stack

Python 3.12, FastAPI, SQLAlchemy, SQLite, RapidFuzz, Next.js, TypeScript, Tailwind CSS, Apache ECharts and SVG. Docker Compose configuration is included for deployment testing.

## Features

- Search and filter tenders by item, buyer, vendor, state, financial year, source and indicator.
- Inspect dates, award information, input values, repairs and missing stages.
- Check short bidding windows, single bids, vendor concentration, unusually high award-to-estimate ratios, rejected competing bids and repeated amendments.
- Explore the Assam co-bidding graph and open source-linked tender records.
- Download an HTML brief, print it to PDF and edit an RTI request locally.

## Data and limitations

The demonstration uses real public records. Sources include the OCP Data Registry publications for Assam and Himachal Pradesh, CivicDataLab's Assam files and one public GeM result. The Himachal publisher linked state tenders to CPPP awards. Individual suppliers are masked. The method mapping in Himachal is an explicit, reversible assumption.

The award comparison measures total values relative to estimates. The GeM result is excluded from unit pricing because uniform specifications could not be verified. No comparable GeM quote group or final-payment data is available. The prototype does not claim a market price or a cost overrun.
