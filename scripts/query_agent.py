#!/usr/bin/env python3
"""
Invoke the Bedrock Agent with a natural language query and stream the response.

Usage:
    python scripts/query_agent.py "What should we offer customer C-1234 to prevent churn?"

Environment / config (in order of precedence):
    FINTECH_AGENT_ID        Bedrock Agent ID
    FINTECH_AGENT_ALIAS_ID  Bedrock Agent alias ID
    AWS_REGION              AWS region (default: us-east-1)

These are written to .agent_config by `make deploy` automatically.
You can also set them manually or export them from Terraform:
    export FINTECH_AGENT_ID=$(cd terraform && terraform output -raw agent_id)
    export FINTECH_AGENT_ALIAS_ID=$(cd terraform && terraform output -raw agent_alias_id)
"""

import argparse
import json
import os
import sys
import uuid

import boto3
from botocore.exceptions import ClientError

CONFIG_FILE = os.path.join(os.path.dirname(__file__), "..", ".agent_config")


def load_config() -> dict:
    config = {}
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE) as f:
            for line in f:
                line = line.strip()
                if "=" in line and not line.startswith("#"):
                    k, _, v = line.partition("=")
                    config[k.strip()] = v.strip()

    return {
        "agent_id": os.environ.get("FINTECH_AGENT_ID") or config.get("FINTECH_AGENT_ID", ""),
        "agent_alias_id": os.environ.get("FINTECH_AGENT_ALIAS_ID") or config.get("FINTECH_AGENT_ALIAS_ID", ""),
        "region": os.environ.get("AWS_REGION") or config.get("AWS_REGION", "us-east-1"),
    }


def invoke_agent(query: str, agent_id: str, agent_alias_id: str, region: str, verbose: bool = False) -> str:
    client = boto3.client("bedrock-agent-runtime", region_name=region)
    session_id = str(uuid.uuid4())

    if verbose:
        print(f"\n[config] agent_id={agent_id}  alias={agent_alias_id}  region={region}")
        print(f"[config] session_id={session_id}\n")

    try:
        response = client.invoke_agent(
            agentId=agent_id,
            agentAliasId=agent_alias_id,
            sessionId=session_id,
            inputText=query,
            enableTrace=verbose,
        )
    except ClientError as e:
        print(f"[error] Failed to invoke agent: {e}", file=sys.stderr)
        sys.exit(1)

    output_parts = []
    for event in response.get("completion", []):
        if "chunk" in event:
            chunk_bytes = event["chunk"].get("bytes", b"")
            output_parts.append(chunk_bytes.decode("utf-8"))

        if verbose and "trace" in event:
            trace = event["trace"].get("trace", {})
            if "orchestrationTrace" in trace:
                orch = trace["orchestrationTrace"]
                if "rationale" in orch:
                    print(f"\n[trace:rationale] {orch['rationale'].get('text', '')}")
                if "invocationInput" in orch:
                    inv = orch["invocationInput"]
                    if "actionGroupInvocationInput" in inv:
                        ag = inv["actionGroupInvocationInput"]
                        print(f"[trace:tool_call] {ag.get('function')}({ag.get('parameters', [])})")
                if "observation" in orch:
                    obs = orch["observation"]
                    if "actionGroupInvocationOutput" in obs:
                        out = obs["actionGroupInvocationOutput"]
                        print(f"[trace:tool_result] {out.get('text', '')[:200]}...")

    return "".join(output_parts)


def main():
    parser = argparse.ArgumentParser(description="Query the FinTech Bedrock Agent")
    parser.add_argument("query", nargs="?", help="Natural language query")
    parser.add_argument("--verbose", "-v", action="store_true", help="Show agent reasoning trace")
    parser.add_argument("--agent-id", help="Override FINTECH_AGENT_ID")
    parser.add_argument("--alias-id", help="Override FINTECH_AGENT_ALIAS_ID")
    parser.add_argument("--region", help="Override AWS_REGION")
    args = parser.parse_args()

    if not args.query:
        parser.print_help()
        print("\nExample queries:")
        print('  "What should we offer customer C-1234 to prevent churn?"')
        print('  "Give me a full picture of customer C-5678 including risk and recent activity"')
        print('  "Which of our premium customers haven\'t traded in 30 days?"')
        sys.exit(0)

    config = load_config()
    agent_id = args.agent_id or config["agent_id"]
    agent_alias_id = args.alias_id or config["agent_alias_id"]
    region = args.region or config["region"]

    if not agent_id or not agent_alias_id:
        print(
            "[error] Agent ID and alias ID are required.\n"
            "Run `make deploy` or set FINTECH_AGENT_ID and FINTECH_AGENT_ALIAS_ID.",
            file=sys.stderr,
        )
        sys.exit(1)

    print(f"Query: {args.query}\n{'─' * 60}")
    answer = invoke_agent(args.query, agent_id, agent_alias_id, region, verbose=args.verbose)
    print(answer)


if __name__ == "__main__":
    main()
