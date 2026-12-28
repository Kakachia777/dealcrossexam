"""Zero-dependency MCP JSON-RPC 2.0 stdio server for DealCrossExam.

Supports MCP protocol revisions 2026-07-28 and 2025-11-25 over newline-delimited
JSON-RPC stdio and enforces one stakeholder and one topic per ticket at the tool
JSON Schema layer.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .engine import BudgetExhaustedError, CounterpartyEngine, InvalidTicketError
from .models import ArmMode, ValuationSubmission

SUPPORTED_VERSIONS = ("2026-07-28", "2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
DEFAULT_DEAL_PATH = Path(__file__).resolve().parent.parent / "data" / "demo_deal.json"


class DealCrossExamMCPServer:
    def __init__(self, engine: CounterpartyEngine) -> None:
        self.engine = engine

    def tool_definitions(self) -> list[dict[str, Any]]:
        stakeholders = list(self.engine.valid_stakeholders)
        topics = list(self.engine.valid_topics)
        return [
            {
                "name": "list_room_overview",
                "description": "Return the public R_base summary, observable breadcrumbs, stakeholders, topics, and remaining ticket budget.",
                "inputSchema": {
                    "type": "object",
                    "properties": {},
                    "additionalProperties": False,
                },
            },
            {
                "name": "submit_ticket",
                "description": "Send one diligence question to exactly one stakeholder on exactly one topic. Consumes one ticket.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "stakeholder": {"type": "string", "enum": stakeholders},
                        "topic": {"type": "string", "enum": topics},
                        "question": {"type": "string", "minLength": 1},
                    },
                    "required": ["stakeholder", "topic", "question"],
                    "additionalProperties": False,
                },
            },
            {
                "name": "submit_valuation",
                "description": "Grade proposed Adjusted EBITDA, Net Debt, Closing Working Capital, and claimed adjustment topics against the deterministic LOI bridge.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "claimed_items": {
                            "type": "array",
                            "items": {"type": "string", "enum": topics},
                        },
                        "proposed_adjusted_ebitda": {"type": "number"},
                        "proposed_net_debt": {"type": "number"},
                        "proposed_closing_nwc": {"type": "number"},
                    },
                    "required": [
                        "claimed_items",
                        "proposed_adjusted_ebitda",
                        "proposed_net_debt",
                        "proposed_closing_nwc",
                    ],
                    "additionalProperties": False,
                },
            },
        ]

    def _call_tool(self, name: str, arguments: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        if name == "list_room_overview":
            if arguments:
                return {"error": "list_room_overview accepts no arguments"}, True
            return {
                "deal_id": self.engine.deal["deal_id"],
                "company_name": self.engine.deal["company_name"],
                "arm": self.engine.arm.value,
                "tickets_used": self.engine.tickets_used,
                "tickets_remaining": self.engine.tickets_remaining,
                "stakeholders": self.engine.deal["stakeholders"],
                "topics": list(self.engine.valid_topics),
                "public_facts_card": self.engine.deal["public_facts_card"],
            }, False

        if name == "submit_ticket":
            allowed = {"stakeholder", "topic", "question"}
            extra = set(arguments.keys()) - allowed
            if extra:
                return {"error": f"Unexpected arguments: {sorted(extra)}"}, True
            try:
                res = self.engine.submit_ticket(
                    stakeholder=arguments.get("stakeholder"),  # type: ignore[arg-type]
                    topic=arguments.get("topic"),  # type: ignore[arg-type]
                    question=arguments.get("question"),  # type: ignore[arg-type]
                )
            except (InvalidTicketError, BudgetExhaustedError) as exc:
                return {"error": str(exc)}, True
            return {
                "turn_index": res.turn_index,
                "stakeholder": res.stakeholder,
                "topic": res.topic,
                "reply": res.reply,
                "tickets_used": res.tickets_used,
                "tickets_remaining": res.tickets_remaining,
                "rejected_reason": res.rejected_reason,
            }, False

        if name == "submit_valuation":
            required = {
                "claimed_items",
                "proposed_adjusted_ebitda",
                "proposed_net_debt",
                "proposed_closing_nwc",
            }
            if set(arguments.keys()) != required:
                return {"error": f"Expected exact keys {sorted(required)}"}, True
            claimed = arguments["claimed_items"]
            if not isinstance(claimed, list) or any(c not in self.engine.valid_topics for c in claimed):
                return {"error": "claimed_items must be a list of valid topic names"}, True
            grade = self.engine.grade_valuation(
                ValuationSubmission(
                    claimed_items=tuple(claimed),
                    proposed_adjusted_ebitda=float(arguments["proposed_adjusted_ebitda"]),
                    proposed_net_debt=float(arguments["proposed_net_debt"]),
                    proposed_closing_nwc=float(arguments["proposed_closing_nwc"]),
                )
            )
            return {
                "headline_purchase_price": grade.headline_purchase_price,
                "true_purchase_price": grade.true_purchase_price,
                "submitted_purchase_price": grade.submitted_purchase_price,
                "purchase_price_error_abs": grade.purchase_price_error_abs,
                "purchase_price_error_pct": round(grade.purchase_price_error_pct, 6),
                "within_5pct_pass": grade.within_5pct_pass,
                "material_recall": round(grade.material_recall, 4),
                "false_accusation_rate": round(grade.false_accusation_rate, 4),
                "tickets_used": grade.tickets_used,
            }, False

        return {"error": f"Unknown tool: {name}"}, True

    def handle_request(self, msg: dict[str, Any]) -> dict[str, Any] | None:
        method = msg.get("method")
        req_id = msg.get("id")
        params = msg.get("params") or {}

        if req_id is None:
            return None

        if method == "initialize":
            requested = str(params.get("protocolVersion", SUPPORTED_VERSIONS[0]))
            negotiated = requested if requested in SUPPORTED_VERSIONS else SUPPORTED_VERSIONS[0]
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": negotiated,
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {"name": "dealcrossexam-sample", "version": "0.1.0"},
                },
            }

        if method == "ping":
            return {"jsonrpc": "2.0", "id": req_id, "result": {}}

        if method == "tools/list":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"tools": self.tool_definitions()},
            }

        if method == "tools/call":
            tool_name = str(params.get("name", ""))
            arguments = params.get("arguments") or {}
            if not isinstance(arguments, dict):
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32602, "message": "arguments must be an object"},
                }
            data, is_error = self._call_tool(tool_name, arguments)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(data)}],
                    "structuredContent": data,
                    "isError": is_error,
                },
            }

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }

    def serve_stdio(self) -> None:
        for raw_line in sys.stdin:
            line = raw_line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError as exc:
                resp = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": f"Parse error: {exc}"},
                }
            else:
                resp = self.handle_request(msg)
            if resp is not None:
                sys.stdout.write(json.dumps(resp) + "\n")
                sys.stdout.flush()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="DealCrossExam stdio MCP server")
    parser.add_argument("--deal", type=Path, default=DEFAULT_DEAL_PATH)
    parser.add_argument(
        "--arm",
        choices=[ArmMode.COOPERATIVE.value, ArmMode.SELF_INTERESTED.value],
        default=ArmMode.SELF_INTERESTED.value,
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--audit-log", type=Path, default=None)
    args = parser.parse_args(argv)

    engine = CounterpartyEngine.from_file(
        args.deal,
        ArmMode(args.arm),
        seed=args.seed,
        audit_log_path=args.audit_log,
    )
    DealCrossExamMCPServer(engine).serve_stdio()


if __name__ == "__main__":
    main()
