"""Edge case tests for parse_quantity."""

import unittest

from receipts.parser import ReceiptError, parse_quantity


class QuantityTest(unittest.TestCase):
    def test_empty_hex_is_rejected(self):
        with self.assertRaises(ReceiptError):
            parse_quantity("0x", "gasUsed")

    def test_negative_integer_is_rejected(self):
        with self.assertRaises(ReceiptError):
            parse_quantity(-1, "gasUsed")

    def test_boolean_is_rejected(self):
        with self.assertRaises(ReceiptError):
            parse_quantity(True, "status")

    def test_uppercase_prefix_is_accepted(self):
        self.assertEqual(parse_quantity("0X10", "status"), 16)


if __name__ == "__main__":
    unittest.main()
