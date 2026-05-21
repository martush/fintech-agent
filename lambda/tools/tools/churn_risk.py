import json
import os

_DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "mock_data", "churn_scores.json")


def _load() -> dict:
    with open(_DATA_PATH) as f:
        return json.load(f)


def handle(customer_id: str) -> dict:
    scores = _load()
    data = scores.get(customer_id)
    if not data:
        return {"error": f"No churn data for customer {customer_id}"}
    return {"customer_id": customer_id, **data}
