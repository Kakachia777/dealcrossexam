"""Shared helpers that write the data room files: PDF, Excel, CSV and plain text."""
from __future__ import annotations

import csv
import html
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PAGES, BOOKS = [], []  # waiting to be printed and recalculated, see finish()
INK, HEAD, INPUT = "1F2A37", "E8EDF3", "FFF8E1"
MONEY = '#,##0;(#,##0);"-"'


def pdf(path: Path, title: str, body: str, company: str) -> None:
    page = f"""<!doctype html><meta charset="utf-8"><style>
@page {{ size: A4; margin: 22mm 22mm 20mm; }}
body {{ font: 10.5pt/1.5 "Liberation Serif", Georgia, serif; color: #1b1b1b; }}
.top {{ display: flex; justify-content: space-between; border-bottom: 1px solid #777; padding-bottom: 6px; font: 9pt "Liberation Sans", Arial, sans-serif; color: #555; }}
h1 {{ font: 600 17pt "Liberation Sans", Arial, sans-serif; margin: 22px 0 12px; }}
h2 {{ font: 600 11.5pt "Liberation Sans", Arial, sans-serif; margin: 16px 0 4px; }}
table {{ border-collapse: collapse; width: 100%; margin: 8px 0 12px; font: 9.5pt "Liberation Sans", Arial, sans-serif; }}
td, th {{ border-bottom: 1px solid #ccc; padding: 5px 8px; text-align: left; }} td:last-child, th:last-child {{ text-align: right; }}
p {{ margin: 6px 0; }}</style>
<div class="top"><span>{html.escape(company)}</span><span>Confidential. Invented company, made for testing.</span></div>
<h1>{html.escape(title)}</h1>{body}"""
    path.parent.mkdir(parents=True, exist_ok=True)
    PAGES.append((path, page))


def _print(path: Path, page: str) -> None:
    with tempfile.TemporaryDirectory(prefix="page_", ignore_cleanup_errors=True) as tmp:
        source = Path(tmp) / "page.html"
        source.write_text(page, encoding="utf-8")
        chrome = os.environ.get("CHROME") or shutil.which("chromium") or shutil.which("google-chrome")
        subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
                        f"--user-data-dir={tmp}/profile", f"--print-to-pdf={path}", source.as_uri()], check=True, capture_output=True, timeout=180)


def finish() -> None:
    """Print all waiting pages and let LibreOffice work out all waiting workbooks in one go."""
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(lambda job: _print(*job), PAGES))
    if BOOKS:
        assert len({b.name for b in BOOKS}) == len(BOOKS), "two workbooks share a name"
        with tempfile.TemporaryDirectory(prefix="calc_", ignore_cleanup_errors=True) as tmp:
            subprocess.run(["soffice", "--headless", f"-env:UserInstallation=file://{tmp}/profile", "--convert-to", "xlsx:Calc MS Excel 2007 XML",
                            "--outdir", f"{tmp}/out", *map(str, BOOKS)], check=True, capture_output=True, timeout=300)
            for book in BOOKS:
                book.write_bytes((Path(tmp) / "out" / book.name).read_bytes())
    PAGES.clear()
    BOOKS.clear()


def table(rows: list[list], head: list[str]) -> str:
    cells = lambda r, tag: "<tr>" + "".join(f"<{tag}>{html.escape(str(c))}</{tag}>" for c in r) + "</tr>"
    return "<table>" + cells(head, "th") + "".join(cells(r, "td") for r in rows) + "</table>"


def write_csv(path: Path, head: list[str], rows: list[list]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(head)
        w.writerows(rows)


def text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.strip() + "\n", encoding="utf-8")


def workbook(path: Path, sheets: dict[str, list[list]], widths: dict[str, list[int]] | None = None, bold: dict[str, set[int]] | None = None) -> None:
    """Rows go in as they are, a string that starts with = is a formula. Row 1 is the title, row 3 the header."""
    book = Workbook()
    book.remove(book.active)
    for name, rows in sheets.items():
        ws = book.create_sheet(name)
        rows[1][0] = f"{rows[1][0]}. Invented for testing."
        words = set()  # columns that hold text: heading and cells both go left, with a small gap to the numbers before them
        for c in range(1, max(map(len, rows))):
            first = next((row[c] for row in rows[3:] if len(row) > c and row[c] is not None), None)
            if isinstance(first, str) and not first.startswith("="):
                words.add(c + 1)
        for r, row in enumerate(rows, 1):
            for c, value in enumerate(row, 1):
                cell = ws.cell(r, c, value)
                cell.font = Font(name="Calibri", size=14 if r == 1 else 10, bold=r in (1, 3) or r in (bold or {}).get(name, set()), color=INK)
                if r == 3 and value is not None:
                    cell.fill = PatternFill("solid", fgColor=HEAD)
                    cell.alignment = Alignment(horizontal="left" if c == 1 or c in words else "right", indent=int(c in words), wrap_text=True)
                elif r > 3 and c in words:
                    cell.alignment = Alignment(horizontal="left", indent=1)
                if isinstance(value, (int, float)) or (isinstance(value, str) and value.startswith("=")):
                    cell.number_format = MONEY
                if r in (bold or {}).get(name, set()):
                    cell.border = Border(top=Side(style="thin", color="888888"))
        size = (widths or {}).get(name, [34] + [13] * 40)
        for i in range(1, ws.max_column + 1):
            ws.column_dimensions[get_column_letter(i)].width = size[min(i, len(size)) - 1]
        ws.freeze_panes = "B4"
        ws.sheet_view.showGridLines = False
    path.parent.mkdir(parents=True, exist_ok=True)
    book.save(path)
    BOOKS.append(path)


def bridge(path: Path, company: str, multiple: float, ebitda: float, net_debt: float, working_capital: float, target: float) -> None:
    """The file the buyer hands in. Rows 14 to 23 are empty, everything below is a formula."""
    book = Workbook()
    ws = book.active
    ws.title = "Bridge"
    rows = {
        1: [f"{company}: price bridge"], 2: ["Fill rows 14 to 23, columns A to E. The price updates by itself."],
        4: ["Reported by the seller", "Adjusted EBITDA", "Net debt", "Closing working capital"], 5: ["", ebitda, net_debt, working_capital],
        7: ["EBITDA multiple", multiple], 8: ["Working capital target", target],
        9: ["Price on the reported figures", "=B7*B5-C5+D5-B8"],
        12: ["Corrections"], 13: ["What is corrected", "Effect on Adjusted EBITDA", "Effect on Net debt", "Effect on working capital", "Source"],
        25: ["Corrected figures", "=B5+SUM(B14:B23)", "=C5+SUM(C14:C23)", "=D5+SUM(D14:D23)"], 27: ["Corrected price", "=B7*B25-C25+D25-B8"],
    }
    for r, values in rows.items():
        for c, v in enumerate(values, 1):
            ws.cell(r, c, v)
    for r in range(1, 28):
        for c in range(1, 6):
            cell = ws.cell(r, c)
            cell.font = Font(name="Calibri", size=15 if r == 1 else 10, bold=r in (1, 4, 9, 12, 13, 25, 27), color=INK)
            if r in (4, 13):
                cell.fill = PatternFill("solid", fgColor=HEAD)
                cell.alignment = Alignment(wrap_text=True, vertical="center")
            if 14 <= r <= 23:
                cell.fill = PatternFill("solid", fgColor=INPUT)
                cell.border = Border(bottom=Side(style="hair", color="BBBBBB"))
                cell.alignment = Alignment(wrap_text=c in (1, 5), vertical="top")
            if c in (2, 3, 4) and r not in (4, 13):
                cell.number_format = "0.0" if r == 7 else MONEY
    for letter, width in zip("ABCDE", (52, 20, 18, 20, 58)):
        ws.column_dimensions[letter].width = width
    ws.sheet_view.showGridLines = False
    path.parent.mkdir(parents=True, exist_ok=True)
    book.save(path)
