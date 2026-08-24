"""Command line front end for the transaction receipt parser."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

from . import parser, store


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser for the receipt command."""
    cli = argparse.ArgumentParser(
        prog="receipt",
        description="Parse transaction receipts and report gas and log counts.",
    )
    cli.add_argument("receipts", type=Path, help="JSON file holding a list of receipts")
    cli.add_argument(
        "--failed-only",
        action="store_true",
        help="print only reverted transactions",
    )
    cli.add_argument(
        "--db",
        type=Path,
        default=Path("receipts.sqlite3"),
        help="sqlite database used for the stored summary",
    )
    cli.add_argument(
        "--no-store",
        action="store_true",
        help="skip sqlite entirely and print the parsed rows",
    )
    return cli


def format_row(row) -> str:
    """Render one stored receipt row for stdout."""
    block = row["block_number"] if row["block_number"] is not None else "-"
    return f"{row['tx_hash']}  block={block}  gas={row['gas_used']}  logs={row['log_count']}"


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI, returning a process exit code."""
    args = build_parser().parse_args(argv)
    try:
        receipts = parser.load_receipts(args.receipts)
    except parser.ReceiptError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if not receipts:
        print("no receipts found")
        return 1

    if args.no_store:
        for item in receipts:
            if args.failed_only and not item.failed:
                continue
            block = item.block_number if item.block_number is not None else "-"
            print(f"{item.tx_hash}  block={block}  gas={item.gas_used}  logs={item.log_count}")
        return 0

    connection = store.connect(args.db)
    try:
        store.save_receipts(connection, receipts)
        if args.failed_only:
            rows = store.failed_receipts(connection)
            if not rows:
                print("no failed receipts")
                return 1
            for row in rows:
                print(format_row(row))
        summary = store.totals(connection)
        print(
            f"stored={summary['receipts']} failed={summary['failed']}"
            f" gas={summary['gas_used']} logs={summary['logs']}"
        )
    finally:
        connection.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
