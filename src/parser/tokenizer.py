import re
from dataclasses import dataclass


@dataclass
class Token:
    value: str
    kind: str
    start: int
    end: int


TOKEN_PATTERN = re.compile(
    r"\b(?:KES|KSHS?|USD|EUR|GBP)\b"
    r"|[$€£]"
    r"|-?(?:\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
    r"|[^\W\d_]+(?:['’][^\W\d_]+)*"
    r"|[^\w\s]",
    re.IGNORECASE,
)


def tokenize(text: str) -> list[Token]:
    tokens = []

    for match in TOKEN_PATTERN.finditer(text):
        value = match.group()

        if re.fullmatch(r"-?\d[\d,]*(?:\.\d+)?", value):
            kind = "NUMBER"

        elif value.upper() in {"KES", "KSH", "USD", "KSHS", "EUR", "GBP"} or value in {
            "$",
            "€",
            "£",
        }:
            kind = "CURRENCY"

        elif value.isalpha():
            kind = "WORD"
        else:
            kind = "PUNCTUATION"
        tokens.append(
            Token(value=value, kind=kind, start=match.start(), end=match.end())
        )
    return tokens
