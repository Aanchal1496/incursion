"""Database tables. Portable SQL only: SQLite by default, PostgreSQL through DATABASE_URL."""
from __future__ import annotations

import os
from pathlib import Path

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, MetaData, String, Table, Text, create_engine

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / "data" / "build" / "paardarshi.sqlite"
meta = MetaData()

sources = Table("sources", meta, Column("key", String(40), primary_key=True), Column("title", Text), Column("page", Text), Column("url", Text),
    Column("file", Text), Column("bytes", Integer), Column("sha256", String(64)), Column("downloaded_at", String(40)), Column("licence", Text), Column("origin", Text))

tenders = Table("tenders", meta, Column("id", String(80), primary_key=True), Column("state", String(40), index=True), Column("tender_ref", String(80), index=True),
    Column("ocid", String(120), index=True), Column("title", Text), Column("category", String(20)), Column("product_category", Text), Column("contract_type", Text),
    Column("method_raw", String(60)), Column("method", String(20)), Column("department", Text), Column("buyer", Text, index=True),
    Column("published_at", DateTime), Column("bid_start", DateTime), Column("bid_end", DateTime), Column("bid_opening", DateTime), Column("awarded_at", DateTime),
    Column("window_days", Integer, index=True), Column("estimate", Float), Column("bidders", Integer, index=True), Column("bidders_basis", String(30)),
    Column("bids_rejected", Integer), Column("stage", String(60)), Column("cancelled", Boolean), Column("award_basis", String(30)), Column("award_amount", Float),
    Column("winner_id", ForeignKey("vendors.id"), index=True), Column("fiscal_year", String(7), index=True), Column("corrigenda", Integer), Column("evidence", Text))

vendors = Table("vendors", meta, Column("id", String(20), primary_key=True), Column("state", String(40)), Column("label", Text, index=True), Column("is_organisation", Boolean))

# Organisations only. Individuals' names never enter this database.
vendor_spellings = Table("vendor_spellings", meta, Column("id", Integer, primary_key=True), Column("vendor_id", ForeignKey("vendors.id"), index=True), Column("spelling", Text), Column("uses", Integer))

vendor_matches = Table("vendor_matches", meta, Column("id", Integer, primary_key=True), Column("state", String(40)), Column("kept", Text), Column("other", Text),
    Column("score", Float), Column("merged", Boolean), Column("reason", Text))

awards = Table("awards", meta, Column("id", Integer, primary_key=True), Column("tender_id", ForeignKey("tenders.id"), index=True), Column("position", Integer),
    Column("vendor_id", ForeignKey("vendors.id"), index=True), Column("amount", Float), Column("currency", String(5)), Column("is_winner", Boolean), Column("path", Text))

bids = Table("bids", meta, Column("id", Integer, primary_key=True), Column("tender_id", ForeignKey("tenders.id"), index=True), Column("bid_number", String(40)),
    Column("vendor_id", ForeignKey("vendors.id"), index=True), Column("status", String(60)), Column("is_winner", Boolean))

records = Table("records", meta, Column("id", Integer, primary_key=True), Column("tender_id", ForeignKey("tenders.id"), index=True), Column("source", ForeignKey("sources.key")),
    Column("file", Text), Column("line", Integer))

changes = Table("changes", meta, Column("id", Integer, primary_key=True), Column("tender_id", ForeignKey("tenders.id"), index=True), Column("source", String(40)),
    Column("field", String(40)), Column("raw", Text), Column("clean", Text), Column("rule", String(40), index=True), Column("reason", Text))


def engine(url: str | None = None):
    url = url or os.environ.get("DATABASE_URL")
    if not url:
        DEFAULT.parent.mkdir(parents=True, exist_ok=True)
        url = f"sqlite:///{DEFAULT.as_posix()}"
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    return create_engine(url)
