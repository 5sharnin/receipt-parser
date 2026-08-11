"""Parse JSON transaction receipts and derive gas and log statistics.

The parser accepts both decimal and hex encoded quantities, which is what
node clients emit when receipts are dumped with eth_getTransactionReceipt.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping

REQUIRED_FIELDS = ("transactionHash", "gasUsed", "status")


class ReceiptError(ValueError):
    """Raised when a receipt document is missing fields or holds bad numbers."""


@dataclass(frozen=True)
class Receipt:
    """A normalized subset of a transaction receipt."""

    tx_hash: str
    gas_used: int
    status: int
    log_count: int
    block_number: int | None = None

    @property
    def failed(self) -> bool:
        """True when the receipt reports a reverted transaction."""
        return self.status != 1


def parse_quantity(value: Any, field: str) -> int:
    """Convert a hex string or integer quantity into a non-negative int."""
    if isinstance(value, bool):
        raise ReceiptError(f"{field} must be a quantity, not a boolean")
    if isinstance(value, int):
        if value < 0:
            raise ReceiptError(f"{field} must not be negative")
        return value
    if isinstance(value, str):
        text = value.strip()
        try:
            number = int(text, 16) if text.lower().startswith("0x") else int(text, 10)
        except ValueError as exc:
            raise ReceiptError(f"{field} is not a valid quantity: {value!r}") from exc
        if number < 0:
            raise ReceiptError(f"{field} must not be negative")
        return number
    raise ReceiptError(f"{field} has unsupported type {type(value).__name__}")


def parse_receipt(payload: Mapping[str, Any]) -> Receipt:
    """Normalize one receipt mapping, rejecting incomplete entries."""
    if not isinstance(payload, Mapping):
        raise ReceiptError("receipt entry must be a JSON object")
    missing = [field for field in REQUIRED_FIELDS if field not in payload]
    if missing:
        raise ReceiptError("receipt is missing " + ", ".join(missing))
    tx_hash = payload["transactionHash"]
    if not isinstance(tx_hash, str) or not tx_hash.strip():
        raise ReceiptError("transactionHash must be a non-empty string")
    logs = payload.get("logs") or []
    if not isinstance(logs, list):
        raise ReceiptError("logs must be a list")
    block = payload.get("blockNumber")
    return Receipt(
        tx_hash=tx_hash.strip(),
        gas_used=parse_quantity(payload["gasUsed"], "gasUsed"),
        status=parse_quantity(payload["status"], "status"),
        log_count=len(logs),
        block_number=None if block is None else parse_quantity(block, "blockNumber"),
    )


def load_receipts(path: Path | str) -> list[Receipt]:
    """Read a JSON array, or a {"receipts": [...]} wrapper, from disk."""
    source = Path(path)
    try:
        raw = json.loads(source.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ReceiptError(f"cannot read {source}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ReceiptError(f"{source} is not valid JSON: {exc}") from exc
    if isinstance(raw, Mapping):
        raw = raw.get("receipts", [])
    if not isinstance(raw, list):
        raise ReceiptError("top level document must be a list of receipts")
    return [parse_receipt(item) for item in raw]


def summarize(receipts: Iterable[Receipt]) -> dict[str, int]:
    """Aggregate gas and log totals for a batch of receipts."""
    items = list(receipts)
    return {
        "receipts": len(items),
        "failed": sum(1 for item in items if item.failed),
        "gas_used": sum(item.gas_used for item in items),
        "logs": sum(item.log_count for item in items),
    }
