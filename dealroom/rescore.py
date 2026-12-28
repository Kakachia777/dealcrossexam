"""Score every saved run again from the workbook that was handed in: python3 -m dealroom.rescore [folder]"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from .grade import grade

ROOT = Path(__file__).resolve().parent.parent


def main(folder: str = "runs") -> int:
    same = changed = unfinished = 0
    for file in sorted((ROOT / folder).glob("*/run.json")):
        run = json.loads(file.read_text())
        if not run["score"]:
            unfinished += 1
            continue
        case = json.loads((ROOT / "cases" / run["case"] / "case.json").read_text())
        if grade(case, run["version"], file.parent / "Price bridge.xlsx") == run["score"]:
            same += 1
        else:
            changed += 1
            print("changed:", file.parent.name)
    print(f"{same} runs give the same score, {changed} changed, {unfinished} have no workbook to score")
    return changed


if __name__ == "__main__":
    sys.exit(bool(main(*sys.argv[1:2])))
