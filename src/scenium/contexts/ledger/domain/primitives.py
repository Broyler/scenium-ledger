# contexts/ledger/domain/primitives.py

from typing import NewType
from uuid import UUID

from ulid import ULID

JournalEntryId = NewType("JournalEntryId", ULID)
LedgerLineId = NewType("LedgerLineId", ULID)
LedgerIdempotencyKey = NewType("LedgerIdempotencyKey", UUID)

LedgerSourceId = NewType("LedgerSourceId", str)
LedgerOwnerRef = NewType("LedgerOwnerRef", str)
