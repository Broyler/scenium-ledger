from __future__ import annotations

import pytest

from scenium.contexts.ledger.application.dto import (
    GetAccountBalanceQuery,
    LedgerAccountBalance,
    LedgerBalanceGroupBy,
    LedgerBalanceProjection,
    LedgerBalanceQuery,
)
from scenium.contexts.ledger.application.errors import (
    LedgerPortReturnedMultipleBalancesError,
    LedgerPortReturnedWrongDataError,
)
from scenium.contexts.ledger.application.usecases.get_account_balance import (
    GetAccountBalanceUseCase,
)
from scenium.contexts.ledger.application.usecases.get_ledger_balances import (
    GetLedgerBalancesUseCase,
)
from scenium.contexts.ledger.domain.value_objects import (
    LedgerAccountCode,
)
from tests.ledger.application.fake_journal_entry_repository import (
    FakeJournalEntryRepository,
)
from tests.ledger.application.fake_ledger_balance_read import (
    FakeLedgerBalanceReadPort,
)
from tests.ledger.application.fake_uow import FakeLedgerUnitOfWork
from tests.ledger.unit.helpers import (
    LATER,
    NOW,
    account_ref,
    credit,
    debit,
    dimensions,
    entry_from_lines,
    make_entry,
    money,
)

EVENT_BALANCE_COUNT = 2


def _repo_with_entries() -> FakeJournalEntryRepository:
    repo = FakeJournalEntryRepository()
    entry_1 = entry_from_lines(
        debit(
            LedgerAccountCode.CASH_REFUND_RESERVE,
            1000,
            dims=dimensions(event="event-1", payment="payment-1"),
        ),
        credit(
            LedgerAccountCode.REFUNDABLE_PRINCIPAL_LIABILITY,
            1000,
            dims=dimensions(event="event-1", payment="payment-1"),
        ),
    )
    entry_2 = entry_from_lines(
        debit(
            LedgerAccountCode.CASH_REFUND_RESERVE,
            2000,
            dims=dimensions(event="event-2", payment="payment-2"),
        ),
        credit(
            LedgerAccountCode.REFUNDABLE_PRINCIPAL_LIABILITY,
            2000,
            dims=dimensions(event="event-2", payment="payment-2"),
        ),
    )
    repo.entries[entry_1.entry_id] = entry_1
    repo.entries[entry_2.entry_id] = entry_2
    return repo


@pytest.mark.asyncio
async def test_fake_balance_read_filters_by_exact_account_and_dimensions() -> (
    None
):
    repo = _repo_with_entries()
    port = FakeLedgerBalanceReadPort(repo)

    projection = await port.get_balances(
        LedgerBalanceQuery(
            currency=money(1).currency,
            account_ref=account_ref(LedgerAccountCode.CASH_REFUND_RESERVE),
            dimensions=dimensions(event="event-1"),
            group_by=(LedgerBalanceGroupBy.ACCOUNT,),
        ),
    )

    assert len(projection.balances) == 1
    assert projection.balances[0].balance == money(1000)
    assert projection.balances[0].dimensions == dimensions(event="event-1")


@pytest.mark.asyncio
async def test_fake_balance_read_groups_by_event() -> None:
    repo = _repo_with_entries()
    port = FakeLedgerBalanceReadPort(repo)

    projection = await port.get_balances(
        LedgerBalanceQuery(
            currency=money(1).currency,
            account_code=LedgerAccountCode.CASH_REFUND_RESERVE,
            group_by=(
                LedgerBalanceGroupBy.ACCOUNT,
                LedgerBalanceGroupBy.EVENT,
            ),
        ),
    )

    assert tuple(balance.balance for balance in projection.balances) == (
        money(1000),
        money(2000),
    )
    assert tuple(
        balance.dimensions.event_ref.value
        for balance in projection.balances
        if balance.dimensions.event_ref is not None
    ) == ("event-1", "event-2")


@pytest.mark.asyncio
async def test_fake_balance_read_applies_reversal_to_zero() -> None:
    repo = FakeJournalEntryRepository()
    original = make_entry()
    reversal = type(original).create_reversal(
        original=original.to_projection(),
        reversal_entry_id=make_entry().entry_id,
        idempotency_key=make_entry().idempotency_key,
        occurred_at=NOW,
        posted_at=LATER,
        source_ref=original.source_ref,
        description="reverse",
        line_ids=tuple(line.line_id for line in make_entry().lines),
    )
    repo.entries[original.entry_id] = original
    repo.entries[reversal.entry_id] = reversal
    port = FakeLedgerBalanceReadPort(repo)

    projection = await port.get_balances(
        LedgerBalanceQuery(
            currency=money(1).currency,
            account_ref=account_ref(LedgerAccountCode.CASH_REFUND_RESERVE),
            group_by=(LedgerBalanceGroupBy.ACCOUNT,),
        ),
    )

    assert projection.balances == ()


@pytest.mark.asyncio
async def test_get_account_balance_returns_zero_when_no_rows() -> None:
    uow = FakeLedgerUnitOfWork()
    port = FakeLedgerBalanceReadPort(uow.entries)
    ref = account_ref(LedgerAccountCode.CASH_REFUND_RESERVE)

    balance = await GetAccountBalanceUseCase(uow, port)(
        GetAccountBalanceQuery(account_ref=ref),
    )

    assert balance.account_ref == ref
    assert balance.balance == money(0)
    assert uow.commit_count == 0
    assert uow.rollback_count == 1


@pytest.mark.asyncio
async def test_get_account_balance_returns_single_row() -> None:
    repo = _repo_with_entries()
    uow = FakeLedgerUnitOfWork(entries=repo)
    port = FakeLedgerBalanceReadPort(uow.entries)
    ref = account_ref(LedgerAccountCode.CASH_REFUND_RESERVE)

    balance = await GetAccountBalanceUseCase(uow, port)(
        GetAccountBalanceQuery(
            account_ref=ref,
            dimensions=dimensions(event="event-1"),
        ),
    )

    assert balance.account_ref == ref
    assert balance.balance == money(1000)
    assert port.queries[0].group_by == (LedgerBalanceGroupBy.ACCOUNT,)
    assert uow.commit_count == 0
    assert uow.rollback_count == 1


@pytest.mark.asyncio
async def test_get_account_balance_rejects_multiple_rows_from_port() -> None:
    uow = FakeLedgerUnitOfWork()
    port = FakeLedgerBalanceReadPort(uow.entries)
    ref = account_ref(LedgerAccountCode.CASH_REFUND_RESERVE)
    port.forced_projection = LedgerBalanceProjection(
        currency=ref.currency,
        as_of=None,
        balances=(
            LedgerAccountBalance(ref, dimensions(event="event-1"), money(1)),
            LedgerAccountBalance(ref, dimensions(event="event-2"), money(2)),
        ),
    )

    with pytest.raises(LedgerPortReturnedMultipleBalancesError):
        await GetAccountBalanceUseCase(uow, port)(
            GetAccountBalanceQuery(account_ref=ref),
        )

    assert uow.rollback_count == 1


@pytest.mark.asyncio
async def test_get_account_balance_rejects_wrong_row_from_port() -> None:
    uow = FakeLedgerUnitOfWork()
    port = FakeLedgerBalanceReadPort(uow.entries)
    ref = account_ref(LedgerAccountCode.CASH_REFUND_RESERVE)
    wrong_ref = account_ref(LedgerAccountCode.CASH_PLATFORM_AVAILABLE)
    port.forced_projection = LedgerBalanceProjection(
        currency=ref.currency,
        as_of=None,
        balances=(LedgerAccountBalance(wrong_ref, dimensions(), money(1)),),
    )

    with pytest.raises(LedgerPortReturnedWrongDataError):
        await GetAccountBalanceUseCase(uow, port)(
            GetAccountBalanceQuery(account_ref=ref),
        )

    assert uow.rollback_count == 1


@pytest.mark.asyncio
async def test_get_ledger_balances_passes_query_to_read_port() -> None:
    repo = _repo_with_entries()
    uow = FakeLedgerUnitOfWork(entries=repo)
    port = FakeLedgerBalanceReadPort(uow.entries)
    query = LedgerBalanceQuery(
        currency=money(1).currency,
        account_code=LedgerAccountCode.CASH_REFUND_RESERVE,
        group_by=(LedgerBalanceGroupBy.EVENT,),
    )

    projection = await GetLedgerBalancesUseCase(uow, port)(query)

    assert port.queries == [query]
    assert len(projection.balances) == EVENT_BALANCE_COUNT
    assert uow.commit_count == 0
    assert uow.rollback_count == 1
