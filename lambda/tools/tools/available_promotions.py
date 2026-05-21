import json
import os

_CUSTOMERS_PATH = os.path.join(os.path.dirname(__file__), "..", "mock_data", "customers.json")
_PROMOS_PATH = os.path.join(os.path.dirname(__file__), "..", "mock_data", "promotions.json")


def _load_customers() -> dict:
    with open(_CUSTOMERS_PATH) as f:
        return json.load(f)


def _load_promos() -> list:
    with open(_PROMOS_PATH) as f:
        return json.load(f)


def handle(customer_id: str) -> dict:
    customers = _load_customers()
    customer = customers.get(customer_id)
    if not customer:
        return {"error": f"Customer {customer_id} not found"}

    segment = customer["segment"]
    all_promos = _load_promos()
    eligible = [
        p for p in all_promos
        if segment in p["eligible_segments"] or "all" in p["eligible_segments"]
    ]

    return {
        "customer_id": customer_id,
        "segment": segment,
        "eligible_promotion_count": len(eligible),
        "promotions": eligible,
    }
