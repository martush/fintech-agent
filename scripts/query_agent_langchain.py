#!/usr/bin/env python3
"""
LangChain alternative to the Bedrock Agents implementation.

Uses the same tool handlers and mock data, but orchestrates them locally via
LangChain's tool-calling agent framework with Bedrock as the LLM backend.

This runs entirely without Lambda or deployed infrastructure — useful for local
prototyping and comparing LangChain orchestration vs. native Bedrock Agents.

Requirements:
    pip install langchain langchain-aws

Usage:
    python scripts/query_agent_langchain.py "What should we offer customer C-1234?"
    python scripts/query_agent_langchain.py --verbose "Which premium customers haven't traded in 30 days?"
"""

import argparse
import os
import sys

# Allow importing tool modules from the Lambda package
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lambda", "tools"))

try:
    from langchain_aws import ChatBedrock
    from langchain.agents import AgentExecutor, create_tool_calling_agent
    from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
    from langchain_core.tools import tool
except ImportError:
    print("Install langchain and langchain-aws first:\n  pip install langchain langchain-aws", file=sys.stderr)
    sys.exit(1)

from tools.customer_profile import handle as _customer_profile
from tools.recent_transactions import handle as _recent_transactions
from tools.churn_risk import handle as _churn_risk
from tools.support_tickets import handle as _support_tickets
from tools.available_promotions import handle as _available_promotions

import json


@tool
def get_customer_profile(customer_id: str) -> str:
    """Retrieve a customer's profile: segment, account age, enrolled products, and lifetime value."""
    return json.dumps(_customer_profile(customer_id=customer_id))


@tool
def get_recent_transactions(customer_id: str, limit: str = "10") -> str:
    """Retrieve a customer's recent transactions including trades, deposits, and payments. Also returns the last trade date."""
    return json.dumps(_recent_transactions(customer_id=customer_id, limit=limit))


@tool
def get_churn_risk(customer_id: str) -> str:
    """Get a customer's churn risk score (0–1) and the contributing factors. Scores above 0.7 are high risk."""
    return json.dumps(_churn_risk(customer_id=customer_id))


@tool
def get_support_tickets(customer_id: str) -> str:
    """Retrieve a customer's support ticket history including status, category, and priority."""
    return json.dumps(_support_tickets(customer_id=customer_id))


@tool
def get_available_promotions(customer_id: str) -> str:
    """Get current promotions available to a customer based on their segment, with targeting guidance."""
    return json.dumps(_available_promotions(customer_id=customer_id))


SYSTEM_PROMPT = """You are a FinTech customer intelligence agent for a wealth management and trading platform.
Answer queries about customers by calling the appropriate tools — in whatever order makes sense — then
synthesise a clear, actionable recommendation with explicit reasoning.

Known customer IDs: C-1001, C-1002, C-1003, C-1004, C-1005, C-1006, C-1007, C-1008,
C-1009, C-1010, C-1011, C-1012, C-1234, C-5678.

For portfolio-wide questions, iterate through the known IDs and filter based on the criteria.

Structure your final answer as: Summary, Key Findings, Recommendation, and Reasoning.
Always cite the specific data points that drove your conclusion."""


def build_agent(model_id: str, region: str, verbose: bool):
    llm = ChatBedrock(
        model_id=model_id,
        region_name=region,
        model_kwargs={"temperature": 0},
    )

    tools = [
        get_customer_profile,
        get_recent_transactions,
        get_churn_risk,
        get_support_tickets,
        get_available_promotions,
    ]

    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT),
        ("human", "{input}"),
        MessagesPlaceholder("agent_scratchpad"),
    ])

    agent = create_tool_calling_agent(llm, tools, prompt)
    return AgentExecutor(agent=agent, tools=tools, verbose=verbose, max_iterations=30)


def main():
    parser = argparse.ArgumentParser(description="Query the FinTech agent via LangChain + Bedrock")
    parser.add_argument("query", nargs="?", help="Natural language query")
    parser.add_argument("--verbose", "-v", action="store_true", help="Show tool calls and reasoning steps")
    parser.add_argument("--model", default="anthropic.claude-3-5-sonnet-20241022-v2:0", help="Bedrock model ID")
    parser.add_argument("--region", default=os.environ.get("AWS_REGION", "us-east-1"), help="AWS region")
    args = parser.parse_args()

    if not args.query:
        parser.print_help()
        sys.exit(0)

    executor = build_agent(args.model, args.region, args.verbose)

    print(f"Query: {args.query}\n{'─' * 60}")
    result = executor.invoke({"input": args.query})
    print(result["output"])


if __name__ == "__main__":
    main()
