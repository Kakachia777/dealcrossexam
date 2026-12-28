"""Score the three first tries again from the Excel files the models handed in: python3 first_tries/check.py   (needs LibreOffice)"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from dealroom.grade import grade  # noqa: E402

for run in sorted((HERE / "runs").iterdir()):
    saved = json.loads((run / "run.json").read_text())
    case = json.loads((HERE / "cases" / saved["case"] / "case.json").read_text())
    again = grade(case, saved["version"], run / "Price bridge.xlsx")
    same = all(again[k] == saved["score"][k] for k in ("points", "price", "correct_price", "sellers_price"))
    sheet = abs(again["sheet_price"] - again["price"]) <= 1
    print(f"{run.name:45} price {again['price']:>10,}  right {again['correct_price']:>10,}  points {again['points']}  {'same as saved' if same and sheet else 'DIFFERENT'}")
    if not (same and sheet):
        sys.exit(1)
