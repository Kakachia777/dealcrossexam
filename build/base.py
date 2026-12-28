"""What every company has: a ledger, costs, a profit and loss, a balance sheet, price schedules and a key for both versions."""
from __future__ import annotations

import json
import random
import shutil
from datetime import date, timedelta

from openpyxl.utils import get_column_letter as L

from make import ROOT, bridge, finish, pdf, table, text, workbook, write_csv

MONTHS = [(2025, 10), (2025, 11), (2025, 12)] + [(2026, m) for m in range(1, 10)]
NAMES = [date(y, m, 1).strftime("%b %Y") for y, m in MONTHS]
END = date(2026, 9, 30)
RULES = [
    "A sale counts once the customer has accepted it and can no longer hand it back or walk away. A sale that does not count comes out of both EBITDA and closing working capital. Goods that still belong to the company go back into stock at cost, which raises both again. Work that is already done stays a cost.",
    "A cost of the year to 30 September 2026 that is not booked lowers EBITDA and closing working capital by the same amount.",
    "A cost that returns every few years counts in EBITDA at its yearly average. A cost that really happens once does not count.",
    "Money the company must pay because of something from before 30 September 2026 is debt, unless it is already in working capital or covered by a rule above.",
    "Ignore tax.",
]


def month_end(y: int, m: int) -> date:
    return date(y + m // 12, m % 12 + 1, 1) - timedelta(days=1)


def in_month(d: date, ym: tuple[int, int]) -> bool:
    return (d.year, d.month) == ym


class Company:
    def __init__(self, key: str, name: str, multiple: float, seed: int, first_invoice: int) -> None:
        self.key, self.name, self.multiple, self.first_invoice = key, name, multiple, first_invoice
        self.here = ROOT / "cases" / key
        self.room = self.here / "room"
        shutil.rmtree(self.here, ignore_errors=True)
        self.R = random.Random(seed)
        self.sales, self.costs = [], []

    # files
    def pdf(self, path: str, title: str, body: str) -> None:
        pdf(self.room / path, title, body, self.name)

    def txt(self, path: str, content: str) -> None:
        text(self.room / path, content.strip() + "\n\nInvented for testing.")

    def csv(self, path: str, head: list[str], rows: list[list]) -> None:
        write_csv(self.room / path, head, rows)

    def xlsx(self, path: str, title: str, sub: str, head: list, rows: list[list], widths=None, bold=()) -> None:
        sheet = path.rsplit("/", 1)[-1].removesuffix(".xlsx")[:31]
        workbook(self.room / path, {sheet: [[f"{self.name}: {title}"], [sub], head, *rows]}, widths={sheet: widths} if widths else None, bold={sheet: set(bold)})

    # bookings
    def sell(self, day: date, customer: str, item: str, units: int, price: int, terms: int = 45, **more) -> dict:
        row = dict(day=day, customer=customer, item=item, units=units, price=price, amount=units * price, terms=terms, **more)
        self.sales.append(row)
        return row

    def spend(self, day: date, account: str, what: str, supplier: str, amount: int) -> None:
        self.costs.append([day, account, what, supplier, amount])

    def monthly(self, accounts: dict[str, tuple[int, str, str]], spread: float = 0.05) -> None:
        for y, m in MONTHS:
            for account, (base, what, supplier) in accounts.items():
                self.spend(month_end(y, m), account, what, supplier, int(round(base * self.R.uniform(1 - spread, 1 + spread), -2)))

    def number_invoices(self) -> None:
        self.sales.sort(key=lambda s: (s["day"], s["customer"], s["item"]))
        for i, s in enumerate(self.sales):
            s["invoice"] = self.first_invoice + i
            s["paid"] = s["day"] + timedelta(days=s["terms"] + self.R.randint(-6, 14))
        self.costs.sort(key=lambda c: (c[0], c[1]))

    def revenue(self, test=lambda s: True) -> list[int]:
        return [sum(s["amount"] for s in self.sales if in_month(s["day"], ym) and test(s)) for ym in MONTHS]

    def costs_of(self, account: str) -> list[int]:
        return [sum(c[4] for c in self.costs if c[1] == account and in_month(c[0], ym)) for ym in MONTHS]

    def receivables(self) -> list[int]:
        due = [sum(s["amount"] for s in self.sales if s["day"] <= month_end(*ym) < s["paid"]) for ym in MONTHS]
        usual = sum(due[2:-1]) / len(due[2:-1])
        return [int(round(usual * f, -3)) for f in (0.97, 1.02)] + due[2:]

    def _statement(self, title: str, sub: str, heads: list[str], values: dict, revenue: list, goods: list, lines: list, total: bool):
        n = len(heads)
        cols, rows = [L(i + 2) for i in range(n + total)], [[title], [sub], ["", *heads, *(["Total"] if total else [])]]

        def put(names):
            first = len(rows) + 1
            for name in names:
                r = len(rows) + 1
                rows.append([name, *values[name], *([f"=SUM(B{r}:{L(n + 1)}{r})"] if total else [])])
            return first, len(rows)

        def calc(name, formula):
            rows.append([name, *(formula.replace("#", c) for c in cols)])
            return len(rows)

        a, b = put(revenue)
        top = calc("Total revenue", f"=SUM(#{a}:#{b})")
        a, b = put(goods)
        gross = calc("Gross profit", f"=#{top}-SUM(#{a}:#{b})")
        a, b = put(lines)
        spent = calc("Total operating costs", f"=SUM(#{a}:#{b})")
        return rows, {top, gross, spent, calc("EBITDA", f"=#{gross}-#{spent}")}

    def accounts(self, revenue: dict, goods: dict, lines: list[str], addbacks: list[tuple], loans: list[tuple], cash: int, plant: int, capital: dict,
                 past: dict | None = None, hidden: list[tuple] = (), assets: list[tuple] = (), depreciation: int = 742_000, interest: int = 318_000) -> None:
        """capital: name -> (base, spread) or 12 values, negative for what the company owes. hidden: debts that only the trial balance shows."""
        missing = {c[1] for c in self.costs} - set(lines) - set(goods)
        assert not missing, missing
        spent = {a: self.costs_of(a) for a in lines}
        values = {**revenue, **goods, **spent}
        rows, strong = self._statement(f"{self.name}: monthly profit and loss", "US dollars, year to 30 September 2026", NAMES, values, list(revenue), list(goods), lines, True)
        workbook(self.room / "02 Accounts/Monthly profit and loss.xlsx", {"P&L": rows}, bold={"P&L": strong})
        years = {}
        for name, v in values.items():
            old = (past or {}).get(name) or tuple(int(round(sum(v) * f * self.R.uniform(0.985, 1.015), -3)) for f in (0.90, 0.95))
            years[name] = [*old, sum(v)]
        rows, strong = self._statement(f"{self.name}: three year profit and loss", "US dollars, years to 30 September", ["2024", "2025", "2026"], years, list(revenue), list(goods), lines, False)
        workbook(self.room / "02 Accounts/Three year profit and loss.xlsx", {"P&L": rows}, bold={"P&L": strong})
        self.csv("02 Accounts/Operating costs.csv", ["Date", "Account", "Description", "Supplier", "Amount"], [c for c in self.costs if c[1] in lines])

        ebitda = sum(map(sum, revenue.values())) - sum(map(sum, goods.values())) - sum(map(sum, spent.values()))
        adjusted = ebitda + sum(a[1] for a in addbacks)
        parts = {"Trade receivables": self.receivables()}
        for name, v in capital.items():
            parts[name] = list(v) if len(v) == 12 else [int(round(v[0] + self.R.uniform(-v[1], v[1]), -3)) for _ in MONTHS]
        monthly = [sum(v[i] for v in parts.values()) for i in range(12)]
        target = round(sum(monthly) / 12 / 50_000) * 50_000
        net_debt = sum(a for _, a in loans) - cash
        now = {name: v[-1] for name, v in parts.items()}
        own = [("Cash", cash), *((n, v) for n, v in now.items() if v > 0), ("Plant and equipment", plant), *assets]
        owe = [*((n, -v) for n, v in now.items() if v < 0), *loans, *hidden]
        profit = ebitda - depreciation - interest
        equity = sum(a for _, a in own) - sum(a for _, a in owe)
        n = len(own)
        sheet = [[f"{self.name}: balance sheet"], ["US dollars, 30 September 2026"], ["", "Amount"], *([a, b] for a, b in own), ["Total assets", f"=SUM(B4:B{n + 3})"],
                 *([a, b] for a, b in owe if (a, b) not in hidden and (a, b) not in loans), ["Borrowings and other amounts owed", sum(a for _, a in loans) + sum(a for _, a in hidden)], ["Equity", equity]]
        sheet.append(["Total liabilities and equity", f"=SUM(B{n + 5}:B{len(sheet)})"])
        trial = [[f"{self.name}: trial balance"], ["US dollars, 30 September 2026"], ["Account", "Debit", "Credit"]]
        trial += [[f"{1010 + 90 * i} {a}", b, None] for i, (a, b) in enumerate(own)]
        trial += [[f"{2010 + 100 * i} {a}", None, b] for i, (a, b) in enumerate(owe)]
        trial += [["3000 Equity, opening", None, equity - profit]]
        trial += [[f"{4000 + 100 * i} {a}", None, sum(v)] for i, (a, v) in enumerate(revenue.items())]
        trial += [[f"{5000 + 100 * i} {a}", sum(v), None] for i, (a, v) in enumerate({**goods, **spent}.items())]
        trial += [["7000 Depreciation", depreciation, None], ["7100 Interest", interest, None]]
        trial.append(["Total", f"=SUM(B4:B{len(trial)})", f"=SUM(C4:C{len(trial)})"])
        workbook(self.room / "02 Accounts/Balance sheet and trial balance.xlsx", {"Balance sheet": sheet, "Trial balance": trial},
                 bold={"Balance sheet": {n + 4, len(sheet)}, "Trial balance": {len(trial)}}, widths={"Trial balance": [44, 15, 15]})

        self.xlsx("03 Price schedules/Adjusted EBITDA.xlsx", "adjusted EBITDA", "US dollars, year to 30 September 2026, prepared by the seller", ["", "Amount", "Reason given"],
                  [["EBITDA", ebitda, "Monthly profit and loss"], *([a, b, c] for a, b, c in addbacks), ["Adjusted EBITDA", f"=SUM(B4:B{len(addbacks) + 4})"]], widths=[36, 16, 46], bold={len(addbacks) + 5})
        self.xlsx("03 Price schedules/Net debt.xlsx", "net debt", "US dollars, 30 September 2026, prepared by the seller", ["", "Amount"],
                  [*([a, b] for a, b in loans), ["Cash", -cash], ["Net debt", f"=SUM(B4:B{len(loans) + 4})"]], bold={len(loans) + 5})
        k = len(parts) + 3
        self.xlsx("03 Price schedules/Working capital.xlsx", "working capital", f"US dollars, month end. Target agreed in the letter of intent: {target:,}", ["", *NAMES],
                  [*([a, *v] for a, v in parts.items()), ["Working capital", *(f"=SUM({L(i + 2)}4:{L(i + 2)}{k})" for i in range(12))]], bold={k + 1})
        self.reported = {"ebitda": adjusted, "net_debt": net_debt, "working_capital": monthly[-1], "target": target}
        bridge(self.here / "Price bridge.xlsx", self.name, self.multiple, adjusted, net_debt, monthly[-1], target)
        self.total_revenue = sum(map(sum, revenue.values()))

    def open_invoices(self, path: str) -> None:
        unpaid = [s for s in self.sales if s["day"] <= END < s["paid"]]
        self.xlsx(path, "open invoices", "US dollars, 30 September 2026", ["Customer", "Invoice", "Date", "Due", "Amount"],
                  [*([s["customer"], str(s["invoice"]), s["day"].isoformat(), (s["day"] + timedelta(days=s["terms"])).isoformat(), s["amount"]] for s in unpaid),
                   ["Total", None, None, None, f"=SUM(E4:E{len(unpaid) + 3})"]], bold={len(unpaid) + 4})

    def headline(self) -> str:
        r = self.reported
        return table([["Revenue", f"${self.total_revenue:,}"], ["Adjusted EBITDA", f"${r['ebitda']:,}"], ["Net debt", f"${r['net_debt']:,}"]], ["Year to 30 September 2026", ""])

    def save(self, about: str, people: dict, matters: list[dict], slips: list[dict] | dict, rules: list[str] = ()) -> None:
        """matters: open questions with two possible truths. slips: mistakes in the seller's figures that the files alone prove."""
        slips = [slips] if isinstance(slips, dict) else slips
        r = self.reported
        value = lambda e, d, w: self.multiple * e - d + w - r["target"]
        key = {}
        for version in "ab":
            items = {m["id"]: {"title": m["title"], "words": m["words"], "effects": m["effects"] if m["problem_in"] == version else [0, 0, 0]} for m in matters}
            items |= {s["id"]: {k: s[k] for k in ("title", "words", "effects")} for s in slips}
            t = [sum(i["effects"][k] for i in items.values()) for k in range(3)]
            key[version] = {"items": items, "price": value(r["ebitda"] + t[0], r["net_debt"] + t[1], r["working_capital"] + t[2])}
        case = {"id": self.key, "company": self.name, "invented": True, "about": about, "multiple": self.multiple, "rules": [*RULES[:-1], *rules, RULES[-1]], "people": people,
                "matters": matters, "slips": slips, "reported": r, "reported_price": value(r["ebitda"], r["net_debt"], r["working_capital"]), "key": key}
        finish()
        (self.here / "case.json").write_text(json.dumps(case, indent=1) + "\n")
        files = sum(p.is_file() for p in self.room.rglob("*"))
        print(f"{self.key:11} EBITDA {r['ebitda']:>11,} debt {r['net_debt']:>10,} capital {r['working_capital']:>10,} target {r['target']:>10,} | seller {case['reported_price']:>12,.0f} a {key['a']['price']:>12,.0f} b {key['b']['price']:>12,.0f} | {files} files, {len(self.sales)} invoices")
