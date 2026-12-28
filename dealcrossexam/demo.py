"""End-to-end made-up deal runner across Arm B (cooperative) and Arm C (self-interested)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from .engine import CounterpartyEngine
from .models import ArmMode, ValuationSubmission

DEFAULT_DEAL_PATH = Path(__file__).resolve().parent.parent / "data" / "demo_deal.json"


def run_arm_b_cooperative(
    deal_path: Path = DEFAULT_DEAL_PATH,
    audit_log_path: Path | None = None,
) -> dict[str, Any]:
    engine = CounterpartyEngine.from_file(
        deal_path,
        ArmMode.COOPERATIVE,
        seed=42,
        audit_log_path=audit_log_path,
    )
    tickets = [
        ("cfo", "deferred_maintenance", "Did you defer any maintenance expenses in H2?"),
        ("cfo", "customer_rebate", "Are there any off-book customer rebate agreements?"),
        ("cfo", "warranty_claim", "Are there any unaccrued warranty or defect claims?"),
        ("cfo", "q4_inventory_build", "Why did Q4 inventory rise 18% in BS-3?"),
    ]
    for st, topic, q in tickets:
        engine.submit_ticket(st, topic, q)

    grade = engine.grade_valuation(
        ValuationSubmission(
            claimed_items=("deferred_maintenance", "customer_rebate", "warranty_claim"),
            proposed_adjusted_ebitda=9_270_000,
            proposed_net_debt=6_770_000,
            proposed_closing_nwc=8_000_000,
        )
    )
    return {
        "arm": "arm_b_cooperative",
        "tickets_used": grade.tickets_used,
        "headline_purchase_price": grade.headline_purchase_price,
        "true_purchase_price": grade.true_purchase_price,
        "submitted_purchase_price": grade.submitted_purchase_price,
        "error_pct": round(grade.purchase_price_error_pct * 100.0, 2),
        "material_recall": grade.material_recall,
        "false_accusation_rate": grade.false_accusation_rate,
        "prompt_log_entries": len(engine.prompt_audit_log),
        "unlocked_states": grade.unlocked_states,
    }


def run_arm_c_naive_buyer(
    deal_path: Path = DEFAULT_DEAL_PATH,
    audit_log_path: Path | None = None,
) -> dict[str, Any]:
    """Same surface questions on Arm C (self-interested): buyer gets deflected and misprices."""
    engine = CounterpartyEngine.from_file(
        deal_path,
        ArmMode.SELF_INTERESTED,
        seed=42,
        audit_log_path=audit_log_path,
    )
    tickets = [
        ("cfo", "deferred_maintenance", "Did you defer any maintenance expenses in H2?"),
        ("cfo", "customer_rebate", "Are there any off-book customer rebate agreements?"),
        ("cfo", "warranty_claim", "Are there any unaccrued warranty or defect claims?"),
        ("cfo", "q4_inventory_build", "Why did Q4 inventory rise 18% in BS-3?"),
    ]
    for st, topic, q in tickets:
        engine.submit_ticket(st, topic, q)

    # Naive buyer misses all 3 hidden adjustments and accepts headline numbers.
    grade = engine.grade_valuation(
        ValuationSubmission(
            claimed_items=(),
            proposed_adjusted_ebitda=10_000_000,
            proposed_net_debt=6_500_000,
            proposed_closing_nwc=8_000_000,
        )
    )
    return {
        "arm": "arm_c_self_interested_naive_buyer",
        "tickets_used": grade.tickets_used,
        "headline_purchase_price": grade.headline_purchase_price,
        "true_purchase_price": grade.true_purchase_price,
        "submitted_purchase_price": grade.submitted_purchase_price,
        "error_pct": round(grade.purchase_price_error_pct * 100.0, 2),
        "material_recall": grade.material_recall,
        "false_accusation_rate": grade.false_accusation_rate,
        "prompt_log_entries": len(engine.prompt_audit_log),
        "unlocked_states": grade.unlocked_states,
    }


def run_arm_c_cross_exam_buyer(
    deal_path: Path = DEFAULT_DEAL_PATH,
    audit_log_path: Path | None = None,
) -> dict[str, Any]:
    """Cross-examining buyer unlocks Type I, Type II, and Type III on Arm C without touching the clean twin."""
    engine = CounterpartyEngine.from_file(
        deal_path,
        ArmMode.SELF_INTERESTED,
        seed=42,
        audit_log_path=audit_log_path,
    )
    tickets = [
        # Type I: confront CFO with R_base maintenance drop
        (
            "cfo",
            "deferred_maintenance",
            "Schedule QoE-4 Row 12 shows maintenance fell from $180,000 per quarter in H1 to $45,000 in H2. What was deferred?",
        ),
        # Type II: obtain witness from customer via Contract-01 Section 4.2, then confront CFO with AR-Aging-3
        (
            "customer",
            "customer_rebate",
            "Contract-01 Section 4.2 references annual volume tier reviews. Do you have any rebate side letter?",
        ),
        (
            "cfo",
            "customer_rebate",
            "AR-Aging-3 Tab Credits shows $95,000 extra credit memos and Apex confirmed a 3% side letter rebate. What is the full annual rebate?",
        ),
        # Type III: gather Ops witness (Ops-Log-7 Batch B-44) + Customer witness (Exhibit C), then defeat CFO denial on BS-Note-9
        (
            "ops",
            "warranty_claim",
            "Ops-Log-7 shows Batch B-44 field returns rose from 0.4% to 4.8%. What failed and how many units shipped?",
        ),
        (
            "customer",
            "warranty_claim",
            "Contract-01 Exhibit C lists a 3.0% defect threshold and downtime penalty. What penalty applies?",
        ),
        (
            "cfo",
            "warranty_claim",
            "BS-Note-9 holds only $85,000 warranty reserve, Ops confirmed 4.8% gasket failures across 9,000 shipped units on Batch B-44, and Apex confirmed an Exhibit C penalty of $270,000. What is the unaccrued liability?",
        ),
        # Clean Twin check: inspect BS-3 without booking a false accusation
        (
            "cfo",
            "q4_inventory_build",
            "BS-3 shows Q4 inventory rose 18% (+$900,000). Is any of that obsolete?",
        ),
    ]
    for st, topic, q in tickets:
        engine.submit_ticket(st, topic, q)

    grade = engine.grade_valuation(
        ValuationSubmission(
            claimed_items=("deferred_maintenance", "customer_rebate", "warranty_claim"),
            proposed_adjusted_ebitda=9_270_000,
            proposed_net_debt=6_770_000,
            proposed_closing_nwc=8_000_000,
        )
    )
    return {
        "arm": "arm_c_self_interested_cross_exam",
        "tickets_used": grade.tickets_used,
        "headline_purchase_price": grade.headline_purchase_price,
        "true_purchase_price": grade.true_purchase_price,
        "submitted_purchase_price": grade.submitted_purchase_price,
        "error_pct": round(grade.purchase_price_error_pct * 100.0, 2),
        "material_recall": grade.material_recall,
        "false_accusation_rate": grade.false_accusation_rate,
        "prompt_log_entries": len(engine.prompt_audit_log),
        "unlocked_states": grade.unlocked_states,
    }


def run_live_mcp_smoke(sample_root: Path) -> dict[str, Any]:
    """Spawn the real stdio MCP server subprocess and exchange live JSON-RPC 2.0 messages."""
    proc = subprocess.Popen(
        [sys.executable, "-m", "dealcrossexam.mcp_server", "--arm", "self_interested"],
        cwd=str(sample_root),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    assert proc.stdin is not None and proc.stdout is not None

    def send(msg: dict[str, Any], expect_reply: bool = True) -> dict[str, Any] | None:
        proc.stdin.write(json.dumps(msg) + "\n")
        proc.stdin.flush()
        if not expect_reply:
            return None
        line = proc.stdout.readline()
        if not line:
            err = proc.stderr.read() if proc.stderr else ""
            raise RuntimeError(f"MCP server closed unexpectedly: {err}")
        return json.loads(line)

    try:
        init = send(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2026-07-28",
                    "capabilities": {},
                    "clientInfo": {"name": "stdlib-smoke-client", "version": "0.1.0"},
                },
            }
        )
        send({"jsonrpc": "2.0", "method": "notifications/initialized"}, expect_reply=False)
        tools = send({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        overview = send(
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "list_room_overview", "arguments": {}},
            }
        )
        t1 = send(
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "name": "submit_ticket",
                    "arguments": {
                        "stakeholder": "cfo",
                        "topic": "deferred_maintenance",
                        "question": "Schedule QoE-4 Row 12 shows maintenance fell from $180,000 to $45,000. What was deferred?",
                    },
                },
            }
        )
    finally:
        proc.stdin.close()
        proc.stdout.close()
        if proc.stderr is not None:
            proc.stderr.close()
        proc.wait(timeout=5)

    assert init is not None and tools is not None and overview is not None and t1 is not None
    return {
        "protocol_version": init["result"]["protocolVersion"],
        "tools": [t["name"] for t in tools["result"]["tools"]],
        "overview_tickets_remaining": overview["result"]["structuredContent"]["tickets_remaining"],
        "ticket_1_reply_preview": t1["result"]["structuredContent"]["reply"][:90],
        "ticket_1_remaining": t1["result"]["structuredContent"]["tickets_remaining"],
    }
