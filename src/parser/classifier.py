from .tokenizer import Token
from .vocabulary import TRANSACTION_KEYWORDS


def classify_token(token: Token) -> str | None:
    if token.kind != "WORD":
        return None
    word = token.value.lower()
    for transaction_type, keywords in TRANSACTION_KEYWORDS.items():
        if word in keywords:
            return transaction_type.upper()
    return None
