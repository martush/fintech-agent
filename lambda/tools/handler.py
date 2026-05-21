import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from tools.customer_profile import handle as get_customer_profile
from tools.recent_transactions import handle as get_recent_transactions
from tools.churn_risk import handle as get_churn_risk
from tools.support_tickets import handle as get_support_tickets
from tools.available_promotions import handle as get_available_promotions

HANDLERS = {
    "get_customer_profile": get_customer_profile,
    "get_recent_transactions": get_recent_transactions,
    "get_churn_risk": get_churn_risk,
    "get_support_tickets": get_support_tickets,
    "get_available_promotions": get_available_promotions,
}


def lambda_handler(event, context):
    action_group = event.get("actionGroup", "")
    function_name = event.get("function", "")
    raw_params = event.get("parameters", [])

    params = {p["name"]: p["value"] for p in raw_params}

    handler = HANDLERS.get(function_name)
    if not handler:
        result = {"error": f"Unknown function: {function_name}"}
    else:
        try:
            result = handler(**params)
        except TypeError as e:
            result = {"error": f"Invalid parameters for {function_name}: {e}"}
        except Exception as e:
            result = {"error": str(e)}

    return {
        "messageVersion": "1.0",
        "response": {
            "actionGroup": action_group,
            "function": function_name,
            "functionResponse": {
                "responseBody": {
                    "TEXT": {
                        "body": json.dumps(result, default=str)
                    }
                }
            },
        },
    }
