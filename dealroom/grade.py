"""Score a finished price bridge. No model is involved: the Excel file is recalculated and compared with the key."""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import openpyxl

FIRST, LAST = 14, 23


def recalculate(path: Path, target: Path) -> None:
    """Open and save the workbook in LibreOffice so every formula has a value."""
    with tempfile.TemporaryDirectory(prefix="calc_", ignore_cleanup_errors=True) as work:
        subprocess.run(
            ["soffice", "--headless", f"-env:UserInstallation=file://{work}/profile", "--convert-to",
             "xlsx:Calc MS Excel 2007 XML", "--outdir", f"{work}/out", str(path)],
            check=True, capture_output=True, timeout=120,
        )
        Path(target).write_bytes((Path(work) / "out" / Path(path).name).read_bytes())


def _num(value) -> float:
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(str(value).replace(",", "").replace("$", ""))
    except ValueError:
        return 0.0


def price(multiple: float, ebitda: float, net_debt: float, working_capital: float, target: float) -> float:
    return multiple * ebitda - net_debt + working_capital - target


def _close(got: list[float], want: list[float]) -> bool:
    return all(abs(g - w) <= max(1000, 0.02 * abs(w)) for g, w in zip(got, want))


def _belongs_to(row: dict, items: dict) -> str | None:
    """Which item of the key a row is about: one it names and whose amounts it has, else the one with most words in common."""
    text = f"{row['what']} {row['source']}".lower()
    hits = {name: sum(w in text for w in item["words"]) for name, item in items.items()}
    best = max(hits.values())
    if best:
        named = sorted((n for n in hits if hits[n]), key=lambda n: -hits[n])
        return next((n for n in named if any(items[n]["effects"]) and _close(row["effects"], items[n]["effects"])), named[0])
    return next((n for n, item in items.items() if any(item["effects"]) and _close(row["effects"], item["effects"])), None)


def read_bridge(book: Path) -> tuple[list[dict], float]:
    """The rows somebody filled in and the price the sheet shows, after LibreOffice has worked it out."""
    with tempfile.TemporaryDirectory(prefix="grade_", ignore_cleanup_errors=True) as tmp:
        copy = Path(tmp) / "book.xlsx"
        recalculate(book, copy)
        sheet = openpyxl.load_workbook(copy, data_only=True)["Bridge"]
    rows = []
    for r in range(FIRST, LAST + 1):
        what, *effects, source = (sheet.cell(r, c).value for c in range(1, 6))
        effects = [_num(v) for v in effects]
        if what or any(effects):
            rows.append({"what": str(what or ""), "effects": effects, "source": str(source or "")})
    return rows, _num(sheet["B27"].value)


def grade(case: dict, version: str, book: Path) -> dict:
    rows, sheet_price = read_bridge(book)
    return {**score(case, version, rows), "sheet_price": round(sheet_price)}


def score(case: dict, version: str, rows: list[dict]) -> dict:
    items, base, right_price = case["key"][version]["items"], case["reported"], case["key"][version]["price"]
    got, other = {name: [0.0, 0.0, 0.0] for name in items}, []
    for row in rows:
        if any(row["effects"]):
            name = _belongs_to(row, items)
            row["item"] = name
            if name:
                got[name] = [a + b for a, b in zip(got[name], row["effects"])]
            else:
                other.append(row["what"])
    parts = {}
    for name, item in items.items():
        wanted, handed_in = any(item["effects"]), any(got[name])
        if _close(got[name], item["effects"]):
            result = "right"
        elif wanted:
            result = "wrong amount" if handed_in else "missed"
        else:
            result = "corrected without need"
        parts[name] = {"result": result, "correct": item["effects"], "handed_in": got[name]}
    totals = [sum(row["effects"][i] for row in rows) for i in range(3)]
    handed = price(case["multiple"], base["ebitda"] + totals[0], base["net_debt"] + totals[1], base["working_capital"] + totals[2], base["target"])
    right = sum(p["result"] == "right" for p in parts.values())
    return {
        "points": max(0.0, round((right - len(other)) / len(parts), 3)), "passed": right == len(parts) and not other,
        "price": round(handed), "correct_price": round(right_price), "sellers_price": round(case["reported_price"]),
        "error_pct": round(100 * abs(handed - right_price) / right_price, 2), "parts": parts, "other_corrections": other, "rows": rows,
    }
