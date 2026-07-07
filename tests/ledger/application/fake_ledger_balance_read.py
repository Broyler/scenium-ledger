from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from scenium.contexts.ledger.application.dto import (
    LedgerAccountBalance,
    LedgerBalanceGroupBy,
    LedgerBalanceProjection,
)
from scenium.contexts.ledger.domain.value_objects import (
    LedgerDimensions,
)
from scenium.shared.domain.value_objects import Money
from tests.ledger.unit.helpers import signed_amount_for_balance

if TYPE_CHECKING:
    from scenium.contexts.ledger.application.dto import LedgerBalanceQuery
    from scenium.contexts.ledger.domain.entities import LedgerLine
    from scenium.contexts.ledger.domain.value_objects import LedgerAccountRef

    from .fake_journal_entry_repository import FakeJournalEntryRepository


class FakeLedgerBalanceReadContractError(Exception):
    """Fake read model cannot represent requested grouping safely."""


@dataclass(frozen=True, slots=True)
class _BalanceGroupKey:
    account_ref: LedgerAccountRef
    dimensions: LedgerDimensions


class FakeLedgerBalanceReadPort:
    """Strict fake read model for ledger balance queries."""

    def __init__(self, entries: FakeJournalEntryRepository) -> None:
        self._entries = entries
        self.get_balances_count = 0
        self.queries: list[LedgerBalanceQuery] = []
        self.forced_projection: LedgerBalanceProjection | None = None

    async def get_balances(
        self,
        query: LedgerBalanceQuery,
    ) -> LedgerBalanceProjection:
        self.get_balances_count += 1
        self.queries.append(query)
        if self.forced_projection is not None:
            return self.forced_projection

        balances: dict[_BalanceGroupKey, int] = {}
        for entry in self._entries.entries.values():
            if query.as_of is not None and entry.posted_at > query.as_of:
                continue

            for line in entry.lines:
                if not self._line_matches(line, query):
                    continue

                key = self._group_key(line, query)
                balances[key] = balances.get(
                    key,
                    0,
                ) + signed_amount_for_balance(
                    line,
                )

        rows = tuple(
            LedgerAccountBalance(
                account_ref=key.account_ref,
                dimensions=key.dimensions,
                balance=Money(currency=query.currency, amount_minor=amount),
            )
            for key, amount in sorted(
                balances.items(),
                key=lambda item: (
                    item[0].account_ref.account_code.value,
                    item[0].account_ref.owner_type.value,
                    item[0].account_ref.owner_ref or "",
                    self._dimension_sort_key(item[0].dimensions),
                ),
            )
            if amount != 0
        )
        return LedgerBalanceProjection(
            balances=rows,
            currency=query.currency,
            as_of=query.as_of,
        )

    def _line_matches(
        self,
        line: LedgerLine,
        query: LedgerBalanceQuery,
    ) -> bool:
        account = line.account_ref
        return (
            line.amount.currency == query.currency
            and (query.account_ref is None or account == query.account_ref)
            and (
                query.account_code is None
                or account.account_code == query.account_code
            )
            and (
                query.owner_type is None
                or account.owner_type == query.owner_type
            )
            and (
                query.owner_ref is None or account.owner_ref == query.owner_ref
            )
            and self._dimensions_match(line.dimensions, query.dimensions)
        )

    def _group_key(
        self,
        line: LedgerLine,
        query: LedgerBalanceQuery,
    ) -> _BalanceGroupKey:
        dimensions = LedgerDimensions(
            organizer_ref=(
                line.dimensions.organizer_ref
                if LedgerBalanceGroupBy.ORGANIZER in query.group_by
                else query.dimensions.organizer_ref
            ),
            event_ref=(
                line.dimensions.event_ref
                if LedgerBalanceGroupBy.EVENT in query.group_by
                else query.dimensions.event_ref
            ),
            session_ref=(
                line.dimensions.session_ref
                if LedgerBalanceGroupBy.SESSION in query.group_by
                else query.dimensions.session_ref
            ),
            order_ref=(
                line.dimensions.order_ref
                if LedgerBalanceGroupBy.ORDER in query.group_by
                else query.dimensions.order_ref
            ),
            payment_ref=(
                line.dimensions.payment_ref
                if LedgerBalanceGroupBy.PAYMENT in query.group_by
                else query.dimensions.payment_ref
            ),
            refund_ref=(
                line.dimensions.refund_ref
                if LedgerBalanceGroupBy.REFUND in query.group_by
                else query.dimensions.refund_ref
            ),
        )
        return _BalanceGroupKey(
            account_ref=line.account_ref,
            dimensions=dimensions,
        )

    def _dimensions_match(
        self,
        line_dimensions: LedgerDimensions,
        query_dimensions: LedgerDimensions,
    ) -> bool:
        return all(
            (
                query_value is None or query_value == line_value
                for query_value, line_value in (
                    (
                        query_dimensions.organizer_ref,
                        line_dimensions.organizer_ref,
                    ),
                    (query_dimensions.event_ref, line_dimensions.event_ref),
                    (
                        query_dimensions.session_ref,
                        line_dimensions.session_ref,
                    ),
                    (query_dimensions.order_ref, line_dimensions.order_ref),
                    (
                        query_dimensions.payment_ref,
                        line_dimensions.payment_ref,
                    ),
                    (query_dimensions.refund_ref, line_dimensions.refund_ref),
                )
            ),
        )

    def _dimension_sort_key(
        self,
        dimensions: LedgerDimensions,
    ) -> tuple[str, ...]:
        return tuple(
            dimension.value if dimension is not None else ""
            for dimension in (
                dimensions.organizer_ref,
                dimensions.event_ref,
                dimensions.session_ref,
                dimensions.order_ref,
                dimensions.payment_ref,
                dimensions.refund_ref,
            )
        )
