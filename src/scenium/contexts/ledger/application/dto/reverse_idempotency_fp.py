# contexts/ledger/application/dto/reverse_idempotency_fp.py

from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
from json import dumps

from scenium.contexts.ledger.domain.primitives import JournalEntryId
from scenium.contexts.ledger.domain.value_objects import LedgerSourceRef
from scenium.shared.domain.value_objects import SHA256Fingerprint


@dataclass(frozen=True, slots=True)
class ReverseIdempotencyFingerprint:
    """Отпечаток идемпотентности сторнируемого платежа."""

    source_ref: LedgerSourceRef
    original_entry_id: JournalEntryId
    occurred_at: datetime
    description: str | None

    def __post_init__(self) -> None:
        if self.description is not None:
            description_normalized = self.description.strip()
            if not description_normalized:
                object.__setattr__(self, "description", None)

            else:
                object.__setattr__(self, "description", description_normalized)

    def hash(self) -> SHA256Fingerprint:
        """Хеширует отпечаток по SHA-256."""
        payload = {
            "source_ref": {
                "source_id": self.source_ref.source_id,
                "source_type": self.source_ref.source_type,
                "source_version": self.source_ref.source_version,
            },
            "original_entry_id": str(self.original_entry_id),
            "occurred_at": self.occurred_at.isoformat(),
            "description": self.description,
        }
        return SHA256Fingerprint(
            sha256(dumps(payload, sort_keys=True).encode("utf-8")).hexdigest(),
        )
