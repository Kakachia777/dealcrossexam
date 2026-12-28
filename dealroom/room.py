"""The data room: what the buyer can list, read and search."""
from __future__ import annotations

import subprocess
from functools import lru_cache
from pathlib import Path

import openpyxl
from openpyxl.utils import get_column_letter

ROWS = 120  # rows or lines returned by one read


def _cell(value) -> str:
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:.4f}".rstrip("0").rstrip(".")
    return str(value)


@lru_cache(maxsize=None)
def _lines(path: str, sheet: str | None, formulas: bool) -> tuple[str, ...]:
    p = Path(path)
    if p.suffix == ".xlsx":
        book = openpyxl.load_workbook(p, data_only=not formulas)
        names = [sheet] if sheet else book.sheetnames
        out = []
        for name in names:
            if name not in book.sheetnames:
                raise ValueError(f"no sheet called {name!r}, sheets are {book.sheetnames}")
            ws = book[name]
            letters = [get_column_letter(i + 1) for i in range(ws.max_column)]
            out.append(f"[sheet {name}] row | " + " | ".join(letters))
            for i, row in enumerate(ws.iter_rows(values_only=True), 1):
                if any(v is not None for v in row):
                    out.append(f"{i} | " + " | ".join(_cell(v) for v in row))
        return tuple(out)
    if p.suffix == ".pdf":
        text = subprocess.run(["pdftotext", "-layout", str(p), "-"], capture_output=True, text=True, check=True).stdout
        return tuple(l.rstrip() for l in text.replace("\f", "\n").splitlines() if l.strip())
    return tuple(p.read_text(encoding="utf-8").splitlines())


class DataRoom:
    def __init__(self, folder: Path) -> None:
        self.folder = Path(folder)
        self.files = sorted(str(p.relative_to(self.folder)) for p in self.folder.rglob("*") if p.is_file())

    def list(self) -> str:
        return "\n".join(self.files)

    def read(self, path: str, sheet: str | None = None, start: int = 1, formulas: bool = False) -> str:
        if path not in self.files:
            return f"There is no file called {path!r}. Use list_files to see the exact names."
        try:
            rows = _lines(str(self.folder / path), sheet or None, bool(formulas))
        except ValueError as problem:
            return str(problem)
        start = max(1, int(start or 1))
        part = rows[start - 1 : start - 1 + ROWS]
        end = start - 1 + len(part)
        more = f"\n(lines {start} to {end} of {len(rows)}, read on with start={end + 1})" if end < len(rows) else ""
        head = rows[0] + "\n" if start > 1 and path.endswith(".csv") else ""
        return head + "\n".join(part) + more

    def search(self, text: str, limit: int = 40) -> str:
        needle, hits = str(text).lower().strip(), []
        if len(needle) < 2:
            return "Search for at least two characters."
        for path in self.files:
            for i, line in enumerate(_lines(str(self.folder / path), None, False), 1):
                if needle in line.lower():
                    hits.append(f"{path}, line {i}: {line[:220]}")
        shown = "\n".join(hits[:limit]) or "Nothing found."
        return shown + (f"\n({len(hits) - limit} more lines match)" if len(hits) > limit else "")
