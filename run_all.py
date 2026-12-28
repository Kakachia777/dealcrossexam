#!/usr/bin/env python3
"""Single offline command exercising the entire DealCrossExam clean-room sample."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

from dealcrossexam.demo import (
    run_arm_b_cooperative,
    run_arm_c_cross_exam_buyer,
    run_arm_c_naive_buyer,
    run_live_mcp_smoke,
)
from dealcrossexam.power import main as run_power
from dealcrossexam.tieout import main as run_tieout


def main() -> int:
    root = Path(__file__).resolve().parent
    artifacts = root / "artifacts"
    artifacts.mkdir(exist_ok=True)

    print("=== 1. SYNTHETIC MADE-UP DEAL (ARM B VS ARM C) ===")
    arm_b = run_arm_b_cooperative(audit_log_path=artifacts / "prompt_audit_arm_b.jsonl")
    arm_c_naive = run_arm_c_naive_buyer(audit_log_path=artifacts / "prompt_audit_arm_c_naive.jsonl")
    arm_c_xexam = run_arm_c_cross_exam_buyer(audit_log_path=artifacts / "prompt_audit_arm_c_xexam.jsonl")

    for row in (arm_b, arm_c_naive, arm_c_xexam):
        print(
            f"  {row['arm']:34s} | tickets={row['tickets_used']:2d} | "
            f"submitted=${row['submitted_purchase_price']:>10,.0f} vs true=${row['true_purchase_price']:>10,.0f} "
            f"(err={row['error_pct']:4.2f}%) | recall={row['material_recall']*100:5.1f}% | "
            f"false_acc={row['false_accusation_rate']*100:4.1f}% | prompts_logged={row['prompt_log_entries']}"
        )
    print(f"  Prompt audit logs written to: {artifacts}")

    print("\n=== 2. LIVE STDIO MCP SERVER SMOKE TEST ===")
    mcp_res = run_live_mcp_smoke(root)
    print(
        f"  MCP protocol={mcp_res['protocol_version']} | tools={mcp_res['tools']} | "
        f"remaining_after_t1={mcp_res['ticket_1_remaining']}"
    )
    print(f"  Sample reply: {mcp_res['ticket_1_reply_preview']}...")

    print("\n=== 3. SEC EDGAR RESCALING AND THREE-STATEMENT TIE-OUT ===")
    run_tieout()

    print("\n=== 4. N=18 PAIRED STATISTICAL POWER SCRIPT ===")
    run_power()

    print("\n=== 5. UNIT AND ADVERSARIAL SECURITY TEST SUITE ===")
    suite = unittest.defaultTestLoader.discover(str(root / "tests"), pattern="test_*.py")
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
