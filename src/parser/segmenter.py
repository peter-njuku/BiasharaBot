from dataclasses import dataclass

from .classifier import classify_token
from .tokenizer import Token


@dataclass
class TransactionSegment:
    intent: str
    tokens: list[Token]


def segment_transactions(tokens: list[Token]) -> list[TransactionSegment]:
    segments = []
    current_intent = None
    current_tokens = []

    for token in tokens:
        intent = classify_token(token)

        if intent:
            if current_tokens and current_intent:
                segments.append(
                    TransactionSegment(
                        intent=current_intent,
                        tokens=current_tokens,
                    )
                )
            current_intent = intent
            current_tokens = [token]
        elif current_intent:
            current_tokens.append(token)
    if current_tokens and current_intent:
        segments.append(
            TransactionSegment(
                intent=current_intent,
                tokens=current_tokens,
            )
        )
    return segments
