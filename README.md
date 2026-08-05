# receipt-parser

Parse a JSON dump of transaction receipts and report gas used, log counts,
and which transactions reverted. Quantities can be decimal or hex strings,
which is what node clients emit from eth_getTransactionReceipt.

    python -m receipts.cli receipts.json --failed-only

Parsed rows are written to a sqlite file so later runs can be diffed; pass
--db to pick another path or --no-store for a one-shot read. Tests run with:

    python -m unittest discover -s tests
