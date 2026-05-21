import json
import os

_DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "mock_data", "customers.json")


def _load() -> dict:
    with open(_DATA_PATH) as f:
        return json.load(f)


def handle(customer_id: str) -> dict:
    customers = _load()
    customer = customers.get(customer_id)
    if not customer:
        return {"error": f"Customer {customer_id} not found"}
    return {"customer_id": customer_id, **customer}
