import json
import os

_DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "mock_data", "transactions.json")


def _load() -> dict:
    with open(_DATA_PATH) as f:
        return json.load(f)


def handle(customer_id: str, limit: str = "10") -> dict:
    transactions = _load()
    customer_txns = transactions.get(customer_id, [])
    limit_int = int(limit)
    sliced = customer_txns[:limit_int]

    last_trade_date = None
    for txn in customer_txns:
        if txn.get("type") == "trade":
            last_trade_date = txn["date"]
            break

    return {
        "customer_id": customer_id,
        "transactions": sliced,
        "total_returned": len(sliced),
        "last_trade_date": last_trade_date,
    }
