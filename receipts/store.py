"""SQLite persistence for parsed transaction receipts."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterable

from .parser import Receipt

SCHEMA = """
CREATE TABLE IF NOT EXISTS receipts (
    tx_hash TEXT PRIMARY KEY,
    block_number INTEGER,
    gas_used INTEGER NOT NULL,
    status INTEGER NOT NULL,
    log_count INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS receipts_status_idx ON receipts (status);
"""

SUMMARY_KEYS = ("receipts", "failed", "gas_used", "logs")


def connect(path: Path | str) -> sqlite3.Connection:
    """Open (and create) the receipt database, applying the schema."""
    target = Path(path)
    if target.parent != Path("") and not target.parent.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(target)
    connection.row_factory = sqlite3.Row
    connection.executescript(SCHEMA)
    return connection


def save_receipts(connection: sqlite3.Connection, receipts: Iterable[Receipt]) -> int:
    """Insert or replace receipts, returning the number of rows written."""
    rows = [
        (item.tx_hash, item.block_number, item.gas_used, item.status, item.log_count)
        for item in receipts
    ]
    with connection:
        connection.executemany(
            "INSERT OR REPLACE INTO receipts"
            " (tx_hash, block_number, gas_used, status, log_count)"
            " VALUES (?, ?, ?, ?, ?)",
            rows,
        )
    return len(rows)


def failed_receipts(connection: sqlite3.Connection) -> list[sqlite3.Row]:
    """Return reverted receipts ordered by block number, then hash."""
    cursor = connection.execute(
        "SELECT tx_hash, block_number, gas_used, log_count FROM receipts"
        " WHERE status != 1"
        " ORDER BY block_number IS NULL, block_number, tx_hash"
    )
    return list(cursor)


def totals(connection: sqlite3.Connection) -> dict[str, int]:
    """Aggregate the stored receipts in a single SQL pass."""
    row = connection.execute(
        "SELECT COUNT(*) AS receipts,"
        " COALESCE(SUM(gas_used), 0) AS gas_used,"
        " COALESCE(SUM(log_count), 0) AS logs,"
        " COALESCE(SUM(CASE WHEN status != 1 THEN 1 ELSE 0 END), 0) AS failed"
        " FROM receipts"
    ).fetchone()
    return {key: int(row[key]) for key in SUMMARY_KEYS}
