import json
import os

_DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "mock_data", "support_tickets.json")


def _load() -> dict:
    with open(_DATA_PATH) as f:
        return json.load(f)


def handle(customer_id: str) -> dict:
    tickets = _load()
    customer_tickets = tickets.get(customer_id, [])
    open_count = sum(1 for t in customer_tickets if t["status"] in ("open", "in_progress"))
    high_priority_open = [t for t in customer_tickets if t["status"] in ("open", "in_progress") and t.get("priority") == "high"]

    return {
        "customer_id": customer_id,
        "tickets": customer_tickets,
        "total_tickets": len(customer_tickets),
        "open_count": open_count,
        "has_high_priority_open": len(high_priority_open) > 0,
    }
