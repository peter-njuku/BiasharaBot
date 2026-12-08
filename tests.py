from src.parser.classifier import classify_token
from src.parser.extractor import extract_transactions
from src.parser.segmenter import segment_transactions
from src.parser.tokenizer import tokenize

messages = [
    # Valid sales
    "Sold sugar for 500",
    "Nimeuza unga 300",
    "Sold 5 bags of maize for KES 4500",
    "Sold beans for USD 20",
    "Sold maize for 4500 KES and beans for 2000",
    # Valid expenses
    "Bought cooking oil for 250",
    "Nimenunua sukari 500",
    "Paid transport 150",
    "Bought 2 litres of milk for 300",
    "Bought fertilizer for EUR 50",
    # Multiple transactions
    "Sold sugar for 500 and bought cooking oil for 250",
    "Nimeuza unga 300 na nimelipa fare 100",
    "Sold maize for 4500, beans for 2000 and rice for 1500",
    "Bought oil for 500 and paid transport 200",
    # Invalid or incomplete messages
    "Sold sugar for 0",
    "Sold sugar for -500",
    "Bought oil for 0",
    "Sold sugar",
    "Bought cooking oil",
    "500",
    # Currency defaults and inheritance
    "Sold sugar for 500",
    "Sold sugar for KES 500",
    "Sold sugar for USD 20",
    "Sold sugar for KES 500 and beans for 200",
    "Sold sugar for EUR 50 and bought oil for 20",
    # Quantity versus amount
    "Sold 5 bags of maize for 4500",
    "Sold 10 kg of sugar for 1200",
    "Bought 3 bottles of oil for 900",
    "Sold 2 boxes of soap for 1500",
]


for message in messages:
    tokens = tokenize(message)
    # print("TOKENS:", tokens)
    segments = segment_transactions(tokens)
    # print("SEGMENTS:", segments)
    transactions = extract_transactions(segments)
    # print("Transactions:", transactions)
    print(f"\nMessage: {message}")
    for transaction in transactions:
        print(transaction)

for token in tokenize("Nimeuza unga 300 na nimelipa fare 100"):
    print(token.value, token.kind, classify_token(token))

message = "Nimeuza unga 300 na nimelipa fare 100"

tokens = tokenize(message)
segments = segment_transactions(tokens)

for segment in segments:
    print("INTENT:", segment.intent)
    print("TOKENS:", [token.value for token in segment.tokens])
