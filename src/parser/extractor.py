import re
from decimal import Decimal
from typing import Literal

from src.biasharabot.transactions import Transaction
from src.parser.tokenizer import Token

from .segmenter import TransactionSegment

CURRENCY_MAP: dict[str, str] = {
    "KES": "KES",
    "KSH": "KES",
    "KSHS": "KES",
    "SHILLING": "KES",
    "SHILLINGS": "KES",
    "USD": "USD",
    "DOLLAR": "USD",
    "DOLLARS": "USD",
    "EUR": "EUR",
    "EURO": "EUR",
    "EUROS": "EUR",
    "GBP": "GBP",
    "POUND": "GBP",
    "POUNDS": "GBP",
    "€": "EUR",
    "£": "GBP",
}

QUANTITY_UNITS = {
    "kg",
    "kgs",
    "kilogram",
    "kilograms",
    "g",
    "gram",
    "grams",
    "litre",
    "litres",
    "liter",
    "liters",
    "bag",
    "bags",
    "piece",
    "pieces",
    "pcs",
    "bottle",
    "bottles",
    "packet",
    "packets",
    "box",
    "boxes",
    "dozen",
}

DESCRIPTION_STOPWORDS = {
    "for",
    "kwa",
    "ya",
    "at",
    "na",
    "and",
    "then",
    "of",
}


def normalize_intent(intent: str) -> Literal["sale", "expense"]:
    if intent == "SALE":
        return "sale"
    if intent == "EXPENSE":
        return "expense"
    raise ValueError(f"Unknown transaction intent: {intent}")


def extract_transactions(segments: list[TransactionSegment]) -> list[Transaction]:
    transactions = []

    for segment in segments:
        print("\nINTENT:", segment.intent)
        print("TOKENS:", [token.value for token in segment.tokens])
        tokens = segment.tokens
        last_currency = None

        amount_indices = [
            i
            for i, token in enumerate(tokens)
            if token.kind == "NUMBER" and not is_quantity(tokens, i)
        ]
        for index in amount_indices:
            amount_token = tokens[index]
            amount = Decimal(amount_token.value.replace(",", ""))
            if not amount.is_finite() or amount <= 0:
                continue

            detected_currency = detect_currency(tokens, index)
            if detected_currency:
                last_currency = detected_currency
            currency = last_currency or "KES"

            start = (
                1
                if amount_indices.index(index) == 0
                else (amount_indices[amount_indices.index(index) - 1] + 1)
            )
            description_tokens = tokens[start:index]
            description = " ".join(
                token.value
                for token in description_tokens
                if (
                    token.kind == "WORD"
                    and token.value.lower() not in DESCRIPTION_STOPWORDS
                    and token.value.lower() not in QUANTITY_UNITS
                )
            )
            transactions.append(
                Transaction(
                    transaction_type=normalize_intent(segment.intent),
                    amount=amount,
                    currency=currency,
                    description=description,
                )
            )

    return transactions


def is_quantity(tokens, index):
    if index + 1 >= len(tokens):
        return False
    next_token = tokens[index + 1]
    return next_token.kind == "WORD" and next_token.value.lower() in QUANTITY_UNITS


def detect_currency(tokens: list[Token], amount_index: int):
    if amount_index > 0:
        previous = tokens[amount_index - 1]

        currency = CURRENCY_MAP.get(previous.value.upper())
        if currency:
            return currency
    if amount_index + 1 < len(tokens):
        following = tokens[amount_index + 1]
        currency = CURRENCY_MAP.get(following.value.upper())
        if currency:
            return currency
    return None
