# contexts/ledger/domain/value_objects/ledger_source_ref.py

from dataclasses import dataclass

from scenium.contexts.ledger.domain.errors import LedgerSourceRefInvalidError

LEDGER_SOURCE_STR_MAX_LEN = 256


@dataclass(frozen=True, slots=True)
class LedgerSourceRef:
    """Ссылка на источник платежа в журнале ledger."""

    source_type: str
    source_id: str
    source_version: str | None

    def __post_init__(self) -> None:
        source_type_normalized = self.source_type.strip()
        source_id_normalized = self.source_id.strip()

        if not source_type_normalized or not source_id_normalized:
            raise LedgerSourceRefInvalidError

        if (
            len(source_type_normalized) > LEDGER_SOURCE_STR_MAX_LEN
            or len(source_id_normalized) > LEDGER_SOURCE_STR_MAX_LEN
        ):
            raise LedgerSourceRefInvalidError

        if self.source_version is not None:
            source_version_normalized = self.source_version.strip()
            if len(source_version_normalized) > LEDGER_SOURCE_STR_MAX_LEN:
                raise LedgerSourceRefInvalidError

            if not source_version_normalized:
                object.__setattr__(self, "source_version", None)

            else:
                object.__setattr__(
                    self,
                    "source_version",
                    source_version_normalized,
                )

        object.__setattr__(self, "source_type", source_type_normalized)
        object.__setattr__(self, "source_id", source_id_normalized)
