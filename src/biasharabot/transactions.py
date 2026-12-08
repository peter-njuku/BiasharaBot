from dataclasses import dataclass
from decimal import Decimal
from typing import Literal


@dataclass
class Transaction:
    transaction_type: Literal["sale", "expense"]
    amount: Decimal
    currency: str | None
    description: str | None

    def __post_init__(self):

        if self.description is not None:
            self.description = self.description.strip() or None
