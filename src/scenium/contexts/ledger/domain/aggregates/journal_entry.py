# contexts/ledger/domain/aggregates/journal_entry.py

from datetime import datetime
from typing import Self

from scenium.contexts.ledger.domain.dto import (
    CreateJournalEntryData,
    JournalEntryProjection,
    RehydrateJournalEntryData,
)
from scenium.contexts.ledger.domain.entities import LedgerLine
from scenium.contexts.ledger.domain.errors import (
    JournalEntryCurrencyMismatchError,
    JournalEntryDatetimeNotTzAwareError,
    JournalEntryLinesTooFewError,
    JournalEntryMissingCreditError,
    JournalEntryMissingDebitError,
    JournalEntryPostedBeforeOccurredError,
    JournalEntryReversalOfReversalError,
    JournalEntryReversalSelfReferenceError,
    JournalEntryUnbalancedError,
    LedgerEntryLineIdsNotUniqueError,
    LedgerReversalLineIdsCountMismatchError,
)
from scenium.contexts.ledger.domain.events import (
    JournalEntryPosted,
    JournalEntryReversed,
)
from scenium.contexts.ledger.domain.primitives import (
    JournalEntryId,
    LedgerIdempotencyKey,
    LedgerLineId,
)
from scenium.contexts.ledger.domain.value_objects import (
    JournalEntryStatus,
    LedgerDirection,
    LedgerSourceRef,
)
from scenium.shared.domain.events import DomainEvent
from scenium.shared.domain.helpers import is_tz_aware

JOURNAL_ENTRY_MIN_LINES = 2


class JournalEntry:
    """Агрегат записи в ledger-журнал."""

    _entry_id: JournalEntryId
    _source_ref: LedgerSourceRef
    _idempotency_key: LedgerIdempotencyKey
    _occurred_at: datetime
    _posted_at: datetime
    _description: str | None
    _lines: tuple[LedgerLine, ...]
    _status: JournalEntryStatus
    _reversal_of_entry_id: JournalEntryId | None
    _events: list[DomainEvent]

    def __init__(self) -> None:
        raise TypeError("Используйте .create() или .rehydrate().")

    @classmethod
    def create(cls, data: CreateJournalEntryData) -> Self:
        """Фабрика, создает новый объект записи в журнал."""
        entry = cls.__new__(cls)
        entry._init_state(data.to_rehydrate_data())  # noqa: SLF001
        entry._record_event(  # noqa: SLF001
            JournalEntryPosted(
                aggregate_id=entry.entry_id,
                payload={
                    "posted_at": data.posted_at,
                    "occurred_at": data.occurred_at,
                    "idempotency_key": data.idempotency_key,
                    "source_ref": data.source_ref,
                },
            ),
        )
        return entry

    @classmethod
    def rehydrate(cls, data: RehydrateJournalEntryData) -> Self:
        """Фабрика, воссоздает регидрацией объект записи журнала."""
        entry = cls.__new__(cls)
        entry._init_state(data)  # noqa: SLF001
        return entry

    @classmethod
    def create_reversal(  # noqa: PLR0913
        cls,
        original: JournalEntryProjection,
        reversal_entry_id: JournalEntryId,
        idempotency_key: LedgerIdempotencyKey,
        occurred_at: datetime,
        posted_at: datetime,
        source_ref: LedgerSourceRef,
        description: str | None,
        line_ids: tuple[LedgerLineId, ...],
    ) -> Self:
        """Сторнирование (реверс) записи плажета в журнале."""
        if len(line_ids) != len(original.lines):
            raise LedgerReversalLineIdsCountMismatchError

        if original.reversal_of_entry_id is not None:
            raise JournalEntryReversalOfReversalError

        entry = cls.__new__(cls)
        reversed_lines = tuple(
            LedgerLine(
                line_id=line_ids[idx],
                account_ref=line.account_ref,
                direction=LedgerDirection.switch(line.direction),
                amount=line.amount,
                dimensions=line.dimensions,
                memo=line.memo,
            )
            for idx, line in enumerate(original.lines)
        )
        entry._init_state(  # noqa: SLF001
            RehydrateJournalEntryData(
                entry_id=reversal_entry_id,
                source_ref=source_ref,
                idempotency_key=idempotency_key,
                occurred_at=occurred_at,
                posted_at=posted_at,
                description=description,
                lines=reversed_lines,
                status=JournalEntryStatus.POSTED,
                reversal_of_entry_id=original.entry_id,
            ),
        )
        entry._record_event(  # noqa: SLF001
            JournalEntryReversed(
                aggregate_id=entry.entry_id,
                payload={
                    "reversal_of_entry_id": original.entry_id,
                    "posted_at": posted_at,
                    "occurred_at": occurred_at,
                    "idempotency_key": idempotency_key,
                    "source_ref": source_ref,
                },
            ),
        )
        return entry

    def pull_events(self) -> tuple[DomainEvent, ...]:
        """Получает список событий и очищает их."""
        events = tuple(self._events)
        self._events.clear()
        return events

    def _check_invariants(self) -> None:
        if len(self._lines) < JOURNAL_ENTRY_MIN_LINES:
            raise JournalEntryLinesTooFewError

        if not any(
            line.direction == LedgerDirection.DEBIT for line in self._lines
        ):
            raise JournalEntryMissingDebitError

        if not any(
            line.direction == LedgerDirection.CREDIT for line in self._lines
        ):
            raise JournalEntryMissingCreditError

        # Раз len(lines) >= 2, безопасно
        currency = next(iter(self._lines)).amount.currency

        if not all(line.amount.currency == currency for line in self._lines):
            raise JournalEntryCurrencyMismatchError

        debit_total_minor = 0
        credit_total_minor = 0
        for line in self._lines:
            if line.direction == LedgerDirection.DEBIT:
                debit_total_minor += line.amount.amount_minor
            else:
                credit_total_minor += line.amount.amount_minor

        if debit_total_minor != credit_total_minor:
            raise JournalEntryUnbalancedError

        line_ids_unique = frozenset(line.line_id for line in self._lines)
        if len(line_ids_unique) != len(self._lines):
            raise LedgerEntryLineIdsNotUniqueError

        if self._reversal_of_entry_id == self._entry_id:
            raise JournalEntryReversalSelfReferenceError

    def _check_basic_invariants(self) -> None:
        if not is_tz_aware(self._occurred_at) or not is_tz_aware(
            self._posted_at,
        ):
            raise JournalEntryDatetimeNotTzAwareError

        if isinstance(self._description, str):
            description_normalized = self._description.strip()
            if not description_normalized:
                self._description = None
            else:
                self._description = description_normalized

    def _check_dt_order_invariant(self) -> None:
        if self._posted_at < self._occurred_at:
            raise JournalEntryPostedBeforeOccurredError

    def to_projection(self) -> JournalEntryProjection:
        """Преобразует запись в журнале в проекцию."""
        return JournalEntryProjection(
            entry_id=self._entry_id,
            source_ref=self._source_ref,
            idempotency_key=self._idempotency_key,
            occurred_at=self._occurred_at,
            posted_at=self._posted_at,
            description=self._description,
            lines=self._lines,
            status=self._status,
            reversal_of_entry_id=self._reversal_of_entry_id,
        )

    def _record_event(self, event: DomainEvent) -> None:
        self._events.append(event)

    def _init_state(self, data: RehydrateJournalEntryData) -> None:
        self._entry_id = data.entry_id
        self._source_ref = data.source_ref
        self._idempotency_key = data.idempotency_key
        self._occurred_at = data.occurred_at
        self._posted_at = data.posted_at
        self._description = data.description
        self._lines = data.lines
        self._status = data.status
        self._reversal_of_entry_id = data.reversal_of_entry_id
        self._events = []
        self._check_basic_invariants()
        self._check_invariants()
        self._check_dt_order_invariant()

    @property
    def entry_id(self) -> JournalEntryId:
        """Геттер для идентификатора записи в журнале."""
        return self._entry_id

    @property
    def source_ref(self) -> LedgerSourceRef:
        """Геттер для ссылки на источник записи."""
        return self._source_ref

    @property
    def idempotency_key(self) -> LedgerIdempotencyKey:
        """Геттер для ключа идемпотентности."""
        return self._idempotency_key

    @property
    def occurred_at(self) -> datetime:
        """Геттер для времени возникновения."""
        return self._occurred_at

    @property
    def posted_at(self) -> datetime:
        """Геттер для времени проводки."""
        return self._posted_at

    @property
    def description(self) -> str | None:
        """Геттер для описания."""
        return self._description

    @property
    def lines(self) -> tuple[LedgerLine, ...]:
        """Геттер для строк проводки."""
        return self._lines

    @property
    def status(self) -> JournalEntryStatus:
        """Геттер для статуса записи."""
        return self._status

    @property
    def reversal_of_entry_id(self) -> JournalEntryId | None:
        """Геттер для идентификатора сторнируемой записи."""
        return self._reversal_of_entry_id
