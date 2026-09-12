# receipt-parser

Parse a JSON dump of transaction receipts and report gas used, log counts,
and which transactions reverted. Quantities can be decimal or hex strings,
which is what node clients emit from eth_getTransactionReceipt.

    python -m receipts.cli receipts.json --failed-only

Parsed rows land in a sqlite file (receipts.sqlite3 by default) so later
runs can be diffed; pass --db to choose another path or --no-store for a
one-shot read that leaves no database behind.

Tests:

    python -m unittest discover -s tests
