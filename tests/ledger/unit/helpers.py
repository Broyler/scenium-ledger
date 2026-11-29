from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING
from uuid import uuid4

from ulid import ULID

from scenium.contexts.ledger.domain.aggregates.journal_entry import (
    JournalEntry,
)
from scenium.contexts.ledger.domain.dto import (
    CreateJournalEntryData,
    RehydrateJournalEntryData,
)
from scenium.contexts.ledger.domain.entities import LedgerLine
from scenium.contexts.ledger.domain.primitives import (
    JournalEntryId,
    LedgerIdempotencyKey,
    LedgerLineId,
    LedgerOwnerRef,
)
from scenium.contexts.ledger.domain.value_objects import (
    AccountOwnerType,
    JournalEntryStatus,
    LedgerAccountCode,
    LedgerAccountRef,
    LedgerDimensionRef,
    LedgerDimensions,
    LedgerDirection,
    LedgerSourceRef,
)
from scenium.shared.domain.value_objects import Currency, Money

if TYPE_CHECKING:
    from collections.abc import Iterable

# ruff: noqa: PLR0913

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
LATER = NOW + timedelta(minutes=1)
EARLIER = NOW - timedelta(minutes=1)
NAIVE_NOW = datetime(2026, 1, 1, 12, 0)  # noqa: DTZ001
RUB = Currency(code="RUB", minor_places=2)
USD = Currency(code="USD", minor_places=2)
ORG_REF = LedgerOwnerRef("organizer-1")
OTHER_ORG_REF = LedgerOwnerRef("organizer-2")

DEBIT_POSITIVE_CODES = frozenset(
    {
        LedgerAccountCode.CASH_REFUND_RESERVE,
        LedgerAccountCode.CASH_REFUND_COMMITTED,
        LedgerAccountCode.CASH_REFUND_FEE_COMMITTED,
        LedgerAccountCode.CASH_PLATFORM_AVAILABLE,
        LedgerAccountCode.CASH_ADVANCE_COMMITTED,
        LedgerAccountCode.CASH_PRINCIPAL_ADVANCE_COMMITTED,
        LedgerAccountCode.CASH_TAX_RESERVE_B2C,
        LedgerAccountCode.CASH_TAX_RESERVE_B2B_PENDING,
        LedgerAccountCode.CASH_TAX_RESERVE_B2B_FINAL,
        LedgerAccountCode.CASH_TAX_ROUNDING_PENDING,
        LedgerAccountCode.CASH_TAX_ROUNDING_FINAL,
        LedgerAccountCode.CASH_PSP_REFUND_FEE_RESERVE,
        LedgerAccountCode.CASH_ORGANIZER_PAYOUT_READY,
        LedgerAccountCode.CASH_PLATFORM_WITHDRAWABLE,
        LedgerAccountCode.ORGANIZER_ADVANCE_RECEIVABLE,
        LedgerAccountCode.ORGANIZER_PRINCIPAL_ADVANCE_RECEIVABLE,
        LedgerAccountCode.PSP_ACQUIRING_EXPENSE,
        LedgerAccountCode.PSP_REFUND_EXPENSE,
        LedgerAccountCode.PLATFORM_PROMO_EXPENSE,
        LedgerAccountCode.TAX_EXPENSE_B2C,
        LedgerAccountCode.TAX_EXPENSE_B2B,
        LedgerAccountCode.TAX_ROUNDING_EXPENSE,
        LedgerAccountCode.OWNER_DRAWINGS,
    },
)


def entry_id() -> JournalEntryId:
    return JournalEntryId(ULID())


def line_id() -> LedgerLineId:
    return LedgerLineId(ULID())


def line_ids(count: int) -> tuple[LedgerLineId, ...]:
    return tuple(line_id() for _ in range(count))


def idempotency_key() -> LedgerIdempotencyKey:
    return LedgerIdempotencyKey(uuid4())


def money(amount_minor: int, currency: Currency = RUB) -> Money:
    return Money(currency=currency, amount_minor=amount_minor)


def source_ref(
    source_type: str = "payment.captured",
    source_id: str = "payment-1",
    source_version: str | None = "v1",
) -> LedgerSourceRef:
    return LedgerSourceRef(
        source_type=source_type,
        source_id=source_id,
        source_version=source_version,
    )


def dimensions(
    *,
    organizer: str | None = "organizer-1",
    event: str | None = "event-1",
    order: str | None = "order-1",
    payment: str | None = "payment-1",
    refund: str | None = None,
) -> LedgerDimensions:
    return LedgerDimensions(
        organizer_ref=LedgerDimensionRef(organizer) if organizer else None,
        event_ref=LedgerDimensionRef(event) if event else None,
        order_ref=LedgerDimensionRef(order) if order else None,
        payment_ref=LedgerDimensionRef(payment) if payment else None,
        refund_ref=LedgerDimensionRef(refund) if refund else None,
    )


def account_ref(
    code: LedgerAccountCode,
    *,
    currency: Currency = RUB,
    owner_ref: LedgerOwnerRef | None = None,
) -> LedgerAccountRef:
    if code in (
        LedgerAccountCode.ORGANIZER_ADVANCE_RECEIVABLE,
        LedgerAccountCode.ORGANIZER_PRINCIPAL_ADVANCE_RECEIVABLE,
        LedgerAccountCode.ORGANIZER_CLEARED_PAYABLE,
        LedgerAccountCode.ORGANIZER_PLATFORM_FUNDED_SALE_PAYABLE,
        LedgerAccountCode.ORGANIZER_PAYOUT_PENDING_PAYABLE,
    ):
        return LedgerAccountRef(
            account_code=code,
            owner_type=AccountOwnerType.ORGANIZER,
            owner_ref=owner_ref or ORG_REF,
            currency=currency,
        )

    if code in (
        LedgerAccountCode.TAX_PAYABLE_B2C,
        LedgerAccountCode.TAX_PAYABLE_B2B,
        LedgerAccountCode.TAX_ROUNDING_PAYABLE,
    ):
        return LedgerAccountRef(
            account_code=code,
            owner_type=AccountOwnerType.TAX_AUTHORITY,
            owner_ref=None,
            currency=currency,
        )

    return LedgerAccountRef(
        account_code=code,
        owner_type=AccountOwnerType.PLATFORM,
        owner_ref=None,
        currency=currency,
    )


def line(
    code: LedgerAccountCode,
    direction: LedgerDirection,
    amount_minor: int,
    *,
    currency: Currency = RUB,
    owner_ref: LedgerOwnerRef | None = None,
    dims: LedgerDimensions | None = None,
    memo: str | None = None,
    id_: LedgerLineId | None = None,
) -> LedgerLine:
    return LedgerLine(
        line_id=id_ or line_id(),
        account_ref=account_ref(code, currency=currency, owner_ref=owner_ref),
        direction=direction,
        amount=money(amount_minor, currency),
        dimensions=dims or dimensions(),
        memo=memo,
    )


def debit(
    code: LedgerAccountCode,
    amount_minor: int,
    *,
    currency: Currency = RUB,
    owner_ref: LedgerOwnerRef | None = None,
    dims: LedgerDimensions | None = None,
    memo: str | None = None,
    id_: LedgerLineId | None = None,
) -> LedgerLine:
    return line(
        code,
        LedgerDirection.DEBIT,
        amount_minor,
        currency=currency,
        owner_ref=owner_ref,
        dims=dims,
        memo=memo,
        id_=id_,
    )


def credit(
    code: LedgerAccountCode,
    amount_minor: int,
    *,
    currency: Currency = RUB,
    owner_ref: LedgerOwnerRef | None = None,
    dims: LedgerDimensions | None = None,
    memo: str | None = None,
    id_: LedgerLineId | None = None,
) -> LedgerLine:
    return line(
        code,
        LedgerDirection.CREDIT,
        amount_minor,
        currency=currency,
        owner_ref=owner_ref,
        dims=dims,
        memo=memo,
        id_=id_,
    )


def create_entry_data(
    lines: tuple[LedgerLine, ...],
    *,
    journal_entry_id: JournalEntryId | None = None,
    key: LedgerIdempotencyKey | None = None,
    occurred_at: datetime = NOW,
    posted_at: datetime = LATER,
    source: LedgerSourceRef | None = None,
    description: str | None = " payment captured ",
) -> CreateJournalEntryData:
    return CreateJournalEntryData(
        entry_id=journal_entry_id or entry_id(),
        source_ref=source or source_ref(),
        idempotency_key=key or idempotency_key(),
        occurred_at=occurred_at,
        posted_at=posted_at,
        description=description,
        lines=lines,
    )


def rehydrate_entry_data(
    lines: tuple[LedgerLine, ...],
    *,
    journal_entry_id: JournalEntryId | None = None,
    key: LedgerIdempotencyKey | None = None,
    occurred_at: datetime = NOW,
    posted_at: datetime = LATER,
    source: LedgerSourceRef | None = None,
    description: str | None = " payment captured ",
    status: JournalEntryStatus = JournalEntryStatus.POSTED,
    reversal_of_entry_id: JournalEntryId | None = None,
) -> RehydrateJournalEntryData:
    return RehydrateJournalEntryData(
        entry_id=journal_entry_id or entry_id(),
        source_ref=source or source_ref(),
        idempotency_key=key or idempotency_key(),
        occurred_at=occurred_at,
        posted_at=posted_at,
        description=description,
        lines=lines,
        status=status,
        reversal_of_entry_id=reversal_of_entry_id,
    )


def balanced_entry_lines(amount_minor: int = 1000) -> tuple[LedgerLine, ...]:
    return (
        debit(LedgerAccountCode.CASH_REFUND_RESERVE, amount_minor),
        credit(LedgerAccountCode.REFUNDABLE_PRINCIPAL_LIABILITY, amount_minor),
    )


def make_entry(
    lines_: tuple[LedgerLine, ...] | None = None,
    *,
    journal_entry_id: JournalEntryId | None = None,
    key: LedgerIdempotencyKey | None = None,
    occurred_at: datetime = NOW,
    posted_at: datetime = LATER,
    source: LedgerSourceRef | None = None,
    description: str | None = " payment captured ",
) -> JournalEntry:
    return JournalEntry.create(
        create_entry_data(
            lines_ or balanced_entry_lines(),
            journal_entry_id=journal_entry_id,
            key=key,
            occurred_at=occurred_at,
            posted_at=posted_at,
            source=source,
            description=description,
        ),
    )


def rehydrate_entry(
    lines_: tuple[LedgerLine, ...] | None = None,
    *,
    journal_entry_id: JournalEntryId | None = None,
    key: LedgerIdempotencyKey | None = None,
    occurred_at: datetime = NOW,
    posted_at: datetime = LATER,
    source: LedgerSourceRef | None = None,
    description: str | None = " payment captured ",
    status: JournalEntryStatus = JournalEntryStatus.POSTED,
    reversal_of_entry_id: JournalEntryId | None = None,
) -> JournalEntry:
    return JournalEntry.rehydrate(
        rehydrate_entry_data(
            lines_ or balanced_entry_lines(),
            journal_entry_id=journal_entry_id,
            key=key,
            occurred_at=occurred_at,
            posted_at=posted_at,
            source=source,
            description=description,
            status=status,
            reversal_of_entry_id=reversal_of_entry_id,
        ),
    )


def event_types(entry: JournalEntry) -> tuple[type[object], ...]:
    return tuple(type(event) for event in entry.pull_events())


@dataclass(frozen=True, slots=True)
class AccountBalanceKey:
    code: LedgerAccountCode
    owner_ref: LedgerOwnerRef | None = None
    event_ref: str | None = None


@dataclass
class LedgerBalanceProjection:
    balances: dict[AccountBalanceKey, int] = field(default_factory=dict)

    def apply(self, entries: Iterable[JournalEntry]) -> None:
        for entry in entries:
            for line_ in entry.lines:
                event_ref = (
                    line_.dimensions.event_ref.value
                    if line_.dimensions.event_ref
                    else None
                )
                key = AccountBalanceKey(
                    code=line_.account_ref.account_code,
                    owner_ref=line_.account_ref.owner_ref,
                    event_ref=event_ref,
                )
                amount_minor = signed_amount_for_balance(line_)
                self.balances[key] = self.balances.get(key, 0) + amount_minor

    def by_code(self, code: LedgerAccountCode) -> int:
        return sum(
            amount for key, amount in self.balances.items() if key.code == code
        )

    def by_code_and_event(
        self,
        code: LedgerAccountCode,
        event_ref: str,
    ) -> int:
        return sum(
            amount
            for key, amount in self.balances.items()
            if key.code == code and key.event_ref == event_ref
        )

    def organizer_total(self, code: LedgerAccountCode) -> int:
        return sum(
            amount
            for key, amount in self.balances.items()
            if key.code == code and key.owner_ref == ORG_REF
        )


def signed_amount_for_balance(line_: LedgerLine) -> int:
    amount = line_.amount.amount_minor
    if line_.account_ref.account_code in DEBIT_POSITIVE_CODES:
        return amount if line_.direction == LedgerDirection.DEBIT else -amount
    return amount if line_.direction == LedgerDirection.CREDIT else -amount


def project(entries: Iterable[JournalEntry]) -> LedgerBalanceProjection:
    projection = LedgerBalanceProjection()
    projection.apply(entries)
    return projection


def entry_from_lines(
    *lines_: LedgerLine,
    source_id: str = "scenario",
    source_type: str = "settlement.event",
    event: str = "event-1",
) -> JournalEntry:
    source = source_ref(source_type=source_type, source_id=source_id)
    normalized_lines = tuple(
        LedgerLine(
            line_id=line_.line_id,
            account_ref=line_.account_ref,
            direction=line_.direction,
            amount=line_.amount,
            dimensions=LedgerDimensions(
                organizer_ref=line_.dimensions.organizer_ref,
                event_ref=line_.dimensions.event_ref
                or LedgerDimensionRef(event),
                session_ref=line_.dimensions.session_ref,
                order_ref=line_.dimensions.order_ref,
                payment_ref=line_.dimensions.payment_ref,
                refund_ref=line_.dimensions.refund_ref,
            ),
            memo=line_.memo,
        )
        for line_ in lines_
    )
    return make_entry(normalized_lines, source=source)
