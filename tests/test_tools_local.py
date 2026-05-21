"""
Local unit tests for all five tool handlers.
No AWS credentials or deployed infrastructure required.

Run:  pytest tests/
"""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lambda", "tools"))

from tools.customer_profile import handle as get_customer_profile
from tools.recent_transactions import handle as get_recent_transactions
from tools.churn_risk import handle as get_churn_risk
from tools.support_tickets import handle as get_support_tickets
from tools.available_promotions import handle as get_available_promotions
from handler import lambda_handler


# ─── customer_profile ────────────────────────────────────────────────────────

class TestGetCustomerProfile:
    def test_known_customer(self):
        result = get_customer_profile(customer_id="C-1234")
        assert result["customer_id"] == "C-1234"
        assert result["segment"] == "premium"
        assert "products" in result
        assert "lifetime_value" in result

    def test_vip_customer(self):
        result = get_customer_profile(customer_id="C-5678")
        assert result["segment"] == "vip"
        assert "wealth_management" in result["products"]

    def test_unknown_customer(self):
        result = get_customer_profile(customer_id="C-9999")
        assert "error" in result

    def test_all_customers_have_required_fields(self):
        import json, pathlib
        data = json.loads((pathlib.Path(__file__).parent.parent / "lambda/tools/mock_data/customers.json").read_text())
        for cid, customer in data.items():
            result = get_customer_profile(customer_id=cid)
            assert "segment" in result, f"{cid} missing segment"
            assert "lifetime_value" in result, f"{cid} missing lifetime_value"


# ─── recent_transactions ─────────────────────────────────────────────────────

class TestGetRecentTransactions:
    def test_returns_transactions(self):
        result = get_recent_transactions(customer_id="C-5678")
        assert result["customer_id"] == "C-5678"
        assert isinstance(result["transactions"], list)
        assert result["total_returned"] > 0

    def test_limit_respected(self):
        result = get_recent_transactions(customer_id="C-5678", limit="3")
        assert result["total_returned"] <= 3
        assert len(result["transactions"]) <= 3

    def test_last_trade_date_populated(self):
        result = get_recent_transactions(customer_id="C-1234")
        assert result["last_trade_date"] is not None

    def test_c1234_last_trade_is_old(self):
        result = get_recent_transactions(customer_id="C-1234")
        # Last trade must be before 2026-04-20 (>30 days before 2026-05-20)
        assert result["last_trade_date"] < "2026-04-20"

    def test_empty_customer(self):
        result = get_recent_transactions(customer_id="C-9999")
        assert result["transactions"] == []
        assert result["total_returned"] == 0


# ─── churn_risk ───────────────────────────────────────────────────────────────

class TestGetChurnRisk:
    def test_high_risk_customer(self):
        result = get_churn_risk(customer_id="C-1234")
        assert result["risk_level"] == "high"
        assert result["score"] >= 0.7
        assert "no_recent_trades" in result["factors"]

    def test_low_risk_customer(self):
        result = get_churn_risk(customer_id="C-5678")
        assert result["risk_level"] == "low"
        assert result["score"] < 0.3

    def test_unknown_customer(self):
        result = get_churn_risk(customer_id="C-9999")
        assert "error" in result

    def test_score_in_valid_range(self):
        for cid in ["C-1001", "C-1003", "C-1008", "C-1011", "C-1234"]:
            result = get_churn_risk(customer_id=cid)
            assert 0.0 <= result["score"] <= 1.0, f"{cid} score out of range"


# ─── support_tickets ─────────────────────────────────────────────────────────

class TestGetSupportTickets:
    def test_c1234_has_open_high_priority(self):
        result = get_support_tickets(customer_id="C-1234")
        assert result["has_high_priority_open"] is True
        assert result["open_count"] >= 1

    def test_customer_with_no_tickets(self):
        result = get_support_tickets(customer_id="C-1001")
        assert result["tickets"] == []
        assert result["open_count"] == 0
        assert result["has_high_priority_open"] is False

    def test_ticket_fields_present(self):
        result = get_support_tickets(customer_id="C-1234")
        ticket = result["tickets"][0]
        for field in ("ticket_id", "date", "category", "subject", "status", "priority"):
            assert field in ticket, f"Missing field: {field}"

    def test_unknown_customer_returns_empty(self):
        result = get_support_tickets(customer_id="C-9999")
        assert result["tickets"] == []


# ─── available_promotions ─────────────────────────────────────────────────────

class TestGetAvailablePromotions:
    def test_premium_customer_gets_promotions(self):
        result = get_available_promotions(customer_id="C-1234")
        assert result["segment"] == "premium"
        assert result["eligible_promotion_count"] > 0

    def test_retention_promo_available_for_at_risk(self):
        result = get_available_promotions(customer_id="C-1234")
        types = [p["type"] for p in result["promotions"]]
        assert "retention" in types or "reactivation" in types

    def test_fee_waiver_available_for_premium(self):
        result = get_available_promotions(customer_id="C-1234")
        ids = [p["promo_id"] for p in result["promotions"]]
        assert "PROMO-007" in ids  # Fee Waiver — C-1234 has a fee dispute

    def test_retail_does_not_get_vip_promos(self):
        result = get_available_promotions(customer_id="C-1001")
        ids = [p["promo_id"] for p in result["promotions"]]
        assert "PROMO-002" not in ids  # VIP Concierge Upgrade

    def test_unknown_customer(self):
        result = get_available_promotions(customer_id="C-9999")
        assert "error" in result


# ─── Lambda dispatcher ────────────────────────────────────────────────────────

class TestLambdaHandler:
    def _make_event(self, function_name, **params):
        return {
            "actionGroup": "FinTechTools",
            "function": function_name,
            "parameters": [{"name": k, "value": v} for k, v in params.items()],
        }

    def test_dispatch_customer_profile(self):
        event = self._make_event("get_customer_profile", customer_id="C-5678")
        response = lambda_handler(event, None)
        assert response["messageVersion"] == "1.0"
        body = json.loads(response["response"]["functionResponse"]["responseBody"]["TEXT"]["body"])
        assert body["segment"] == "vip"

    def test_dispatch_churn_risk(self):
        event = self._make_event("get_churn_risk", customer_id="C-1234")
        response = lambda_handler(event, None)
        body = json.loads(response["response"]["functionResponse"]["responseBody"]["TEXT"]["body"])
        assert body["risk_level"] == "high"

    def test_unknown_function_returns_error(self):
        event = self._make_event("nonexistent_tool", customer_id="C-1234")
        response = lambda_handler(event, None)
        body = json.loads(response["response"]["functionResponse"]["responseBody"]["TEXT"]["body"])
        assert "error" in body

    def test_response_structure(self):
        event = self._make_event("get_customer_profile", customer_id="C-1001")
        response = lambda_handler(event, None)
        assert "messageVersion" in response
        assert "response" in response
        assert response["response"]["actionGroup"] == "FinTechTools"
        assert response["response"]["function"] == "get_customer_profile"
