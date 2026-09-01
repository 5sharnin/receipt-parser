"""Tests for the receipt parser, the sqlite store, and the CLI."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from receipts import parser, store
from receipts.cli import main


def sample_payload() -> list[dict]:
    return [
        {
            "transactionHash": "0xaaa",
            "blockNumber": "0x10",
            "gasUsed": "0x5208",
            "status": "0x1",
            "logs": [{"address": "0x1"}, {"address": "0x2"}],
        },
        {
            "transactionHash": "0xbbb",
            "blockNumber": "17",
            "gasUsed": 21000,
            "status": "0x0",
            "logs": [],
        },
    ]


class ParserTest(unittest.TestCase):
    def test_hex_and_decimal_quantities(self):
        receipts = [parser.parse_receipt(item) for item in sample_payload()]
        self.assertEqual(receipts[0].gas_used, 21000)
        self.assertEqual(receipts[0].block_number, 16)
        self.assertEqual(receipts[0].log_count, 2)
        self.assertFalse(receipts[0].failed)
        self.assertTrue(receipts[1].failed)
        self.assertEqual(receipts[1].block_number, 17)

    def test_missing_field_is_rejected(self):
        with self.assertRaises(parser.ReceiptError):
            parser.parse_receipt({"transactionHash": "0x1"})

    def test_bad_quantity_is_rejected(self):
        with self.assertRaises(parser.ReceiptError):
            parser.parse_quantity("not-a-number", "gasUsed")

    def test_summary_totals(self):
        receipts = [parser.parse_receipt(item) for item in sample_payload()]
        summary = parser.summarize(receipts)
        self.assertEqual(summary["receipts"], 2)
        self.assertEqual(summary["failed"], 1)
        self.assertEqual(summary["gas_used"], 42000)
        self.assertEqual(summary["logs"], 2)


class StoreCliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.json_path = self.dir / "receipts.json"
        self.json_path.write_text(json.dumps(sample_payload()), encoding="utf-8")
        self.db_path = self.dir / "store.sqlite3"

    def test_store_roundtrip(self):
        connection = store.connect(self.db_path)
        self.addCleanup(connection.close)
        receipts = parser.load_receipts(self.json_path)
        self.assertEqual(store.save_receipts(connection, receipts), 2)
        self.assertEqual(store.totals(connection)["gas_used"], 42000)
        failed = store.failed_receipts(connection)
        self.assertEqual([row["tx_hash"] for row in failed], ["0xbbb"])

    def test_cli_failed_only(self):
        code = main([str(self.json_path), "--failed-only", "--db", str(self.db_path)])
        self.assertEqual(code, 0)
        self.assertTrue(self.db_path.exists())

    def test_cli_no_store(self):
        code = main([str(self.json_path), "--no-store"])
        self.assertEqual(code, 0)

    def test_cli_reports_bad_json(self):
        broken = self.dir / "broken.json"
        broken.write_text("{", encoding="utf-8")
        self.assertEqual(main([str(broken), "--no-store"]), 2)


if __name__ == "__main__":
    unittest.main()
