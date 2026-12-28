"""Checks for all five companies. Every key is worked out again here from the files and the witnesses' replies, by code that shares nothing with the scripts that made them."""
import csv
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

import openpyxl

from dealroom.grade import grade, score
from dealroom.people import answer, choose
from dealroom.play import play
from dealroom.room import DataRoom, _lines

CASES = Path(__file__).resolve().parent.parent / "cases"
NAMES = ("valves", "software", "food", "contractor", "haulage")
CASE = {n: json.loads((CASES / n / "case.json").read_text()) for n in NAMES}


def rows(name, file):
    with (CASES / name / "room" / file).open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def sheet(name, file, tab=None):
    book = openpyxl.load_workbook(CASES / name / "room" / file, data_only=True)
    return [list(r) for r in book[tab or book.sheetnames[0]].iter_rows(values_only=True)]


def line(name, file, label, tab=None):
    """The row with this name, below the title and the header. Trial balance names start with an account number."""
    return next(r for r in sheet(name, file, tab)[3:] if re.sub(r"^\d{4} ", "", str(r[0])) == label)


def said(name, matter, person, side):
    return next(m for m in CASE[name]["matters"] if m["id"] == matter)["people"][person][side]


def words(name, file):
    return " ".join(_lines(str(CASES / name / "room" / file), None, False))


def money(text):
    return [int(x.replace(",", "")) for x in re.findall(r"\$([\d,]*\d)", text)]


def percent(text):
    return int(re.search(r"(\d+) percent", text).group(1)) / 100


def valves():
    order = next(r for r in rows("valves", "04 Sales/Sales ledger.csv") if r["Units"] == "4600")
    cost = next(r for r in sheet("valves", "05 Operations/Standard costs.xlsx") if r[0] == order["Product"])[3]
    loads = sorted((r["Date"], int(r["Units"])) for r in rows("valves", "05 Operations/Shipping log.csv") if r["Invoice"] == order["Invoice"] and "Lindell" in r["Delivered to"])
    assert len(loads) == 2 and "second load to Lindell" in said("valves", "september_order", "customer", "problem")
    margin = loads[1][1] * (int(order["Unit price"]) - cost)
    tons = int(re.search(r"([\d,]+) tons", said("valves", "furnace", "operations", "problem")).group(1).replace(",", ""))
    furnace = round(line("valves", "03 Price schedules/Adjusted EBITDA.xlsx", "Furnace work")[1] * sum(int(r["Tons melted"]) for r in rows("valves", "05 Operations/Furnace log.csv")) / tons)
    air = next(int(r["Amount"]) for r in rows("valves", "02 Accounts/Operating costs.csv") if "Air freight" in r["Description"])
    billed = next(int(r["Amount"]) for r in rows("valves", "04 Sales/Sales ledger.csv") if r["Product"] == "FREIGHT")
    assert air == billed == line("valves", "03 Price schedules/Adjusted EBITDA.xlsx", "Air freight, June")[1]
    late = sum(int(r["Amount"]) for r in rows("valves", "02 Accounts/Invoices received in October 2026.csv") if "September" in r["Work done"] and r["Booked on"] > "2026-09-30")
    assert "arrives on 30 June 2024" in words("valves", "06 Company/Board minutes, 27 June 2024.pdf")
    loan = line("valves", "02 Accounts/Balance sheet and trial balance.xlsx", "Loan from shareholder", "Trial balance")[2]
    owed = loan + round(loan * percent(said("valves", "owner_loan", "auditor", "problem")) * 27 / 12)  # 27 months to 30 September 2026
    return {"a": (-margin - air - late, owed, -margin - late), "b": (-furnace - air - late, 0, -late)}


def software():
    prices = {k: money(v)[0] for v, k in re.findall(r"(\$[\d,]+)\s+for\s+(\w+)", words("software", "04 Customers/Project agreement, Tarn Logistics.pdf"))}
    assert sum(prices.values()) == line("software", "04 Customers/Projects.xlsx", "Tarn Logistics")[3]
    reply = said("software", "tarn_project", "customer", "problem")
    open_sites = sum(v for k, v in prices.items() if k not in reply)
    assert "Until the end of March" in said("software", "developer_pay", "engineering", "problem")
    pay = sum(line("software", "05 Product/Development costs.xlsx", q)[2] for q in ("Oct to Dec 2025", "Jan to Mar 2026"))
    moved = sum(int(r["Amount"]) for r in rows("software", "02 Accounts/Operating costs.csv") if r["Account"] == "Data centre move")
    too_much = line("software", "03 Price schedules/Adjusted EBITDA.xlsx", "Data centre move")[1] - moved
    invoiced = {r["Invoice"]: int(r["Amount"]) for r in rows("software", "04 Customers/Invoices.csv")}
    double = sum(invoiced[r["Invoice"]] for r in rows("software", "04 Customers/Credit notes, October 2026.csv") if r["Invoice"] in invoiced)
    settled = round(line("software", "02 Accounts/Monthly profit and loss.xlsx", "Subscriptions")[13] * percent(said("software", "patent_letter", "lawyer", "problem")))
    return {"a": (-open_sites - pay - too_much - double, 0, -open_sites - double), "b": (-too_much - double, settled, -double)}


def food():
    assert "nine months" in said("food", "old_batch", "warehouse", "problem")
    stock = sum(r[2] * r[3] for r in sheet("food", "05 Operations/Finished stock by batch.xlsx") if str(r[0]).startswith("B2") and r[6] < "2027-06-30")
    promised, each = int(re.search(r"promised (\d+) jobs", said("food", "grant", "county", "problem")).group(1)), money(said("food", "grant", "county", "problem"))[0]
    back = (promised - line("food", "05 Operations/Staff numbers.xlsx", "Total")[12]) * each
    rebate = round(percent(said("food", "rebate", "buyer", "problem")) * sum(int(r["Amount"]) for r in rows("food", "04 Sales/Sales ledger.csv") if r["Customer"] == "Maddock Stores" and r["Product"] != "OL-24"))
    launch = line("food", "02 Accounts/Three year profit and loss.xlsx", "New range launch")
    assert all(launch[1:4])
    free, locked = money(words("food", "02 Accounts/Letter from Mill Street Bank, 30 September 2026.pdf"))[:2]
    assert free + locked == -line("food", "03 Price schedules/Net debt.xlsx", "Cash")[1]
    return {"a": (-stock - launch[3], back + locked, -stock), "b": (-rebate - launch[3], locked, -rebate)}


def contractor():
    refused = sum(r[3] for r in sheet("contractor", "04 Jobs/Change orders.xlsx") if r[0] == "214" and r[4] >= "2026-05-01")
    assert "before 1 May" in said("contractor", "change_orders", "county", "problem")
    sewer = line("contractor", "04 Jobs/Job list.xlsx", "209")
    yards = int(re.search(r"(\d+) yards to go", words("contractor", "05 Sites/Site report, September 2026.txt")).group(1))
    to_go = yards * money(said("contractor", "sewer_cost", "sites", "problem"))[0]
    lower = round(sewer[7] - sewer[3] * sewer[5] / (sewer[5] + to_go))
    paid = next(int(r["Amount"]) for r in rows("contractor", "02 Accounts/Other income.csv") if "claim" in r["Description"])
    miles = float(re.search(r"Alder Street, ([\d.]+) miles", words("contractor", "05 Sites/Handover, job 188, Alder Street.pdf")).group(1))
    relay = round(miles / 2 * money(said("contractor", "alder_street", "city", "problem"))[0])
    assert line("contractor", "06 Company/Pay list, office.xlsx", "Managing director, Tom Brock")[2] == 0
    manager = sum(money(words("contractor", "06 Company/Letter from Marsh End Recruiting, 3 August 2026.pdf")))
    return {"a": (-refused - paid - manager, 0, -refused), "b": (-lower - paid - manager, relay, -lower)}


def haulage():
    profit = next(int(r["Amount"]) for r in rows("haulage", "02 Accounts/Other income.csv") if "trucks" in r["Description"])
    assert profit == line("haulage", "05 Fleet/Trucks sold.xlsx", "Total")[3]
    due = sum("2026-07-01" <= str(r[1]) <= "2026-09-30" for r in sheet("haulage", "05 Fleet/Service calendar, June 2026.xlsx") if re.fullmatch(r"T\d\d", str(r[0])))
    assert not any(int(r["Big services"]) for r in rows("haulage", "05 Fleet/Workshop jobs.csv")[-3:])
    services = due * money(said("haulage", "services", "workshop", "problem"))[0]
    owed = sum(int(r["Hours, all drivers"]) for r in rows("haulage", "06 Company/Waiting hours at the gates.csv")) * money(said("haulage", "driver_claim", "drivers", "problem"))[0]
    groups = re.findall(r"(\$[\d,]+)\s+for\s+each\s+of\s+T(\d+)\s+to\s+T(\d+)", words("haulage", "05 Fleet/Lease agreement, Quill Leasing.pdf"))
    assert sum(int(b) - int(a) + 1 for _, a, b in groups) == sum(r[2] == "Leased" for r in sheet("haulage", "05 Fleet/Fleet list.xlsx"))
    end = sum(money(p)[0] * (int(b) - int(a) + 1) for p, a, b in groups) * percent(said("haulage", "lease_end", "leasing", "problem"))
    fee = line("haulage", "03 Price schedules/Net debt.xlsx", "Truck loans, Union Plant Finance")[1] * percent(words("haulage", "05 Fleet/Loan agreement, Union Plant Finance.pdf"))
    return {"a": (-services - profit, fee, 0), "b": (-owed - profit, end + fee, -owed)}


def right_rows(name, version):
    return [{"what": i["title"], "effects": [float(e) for e in i["effects"]], "source": "Email 1"} for i in CASE[name]["key"][version]["items"].values() if any(i["effects"])]


class Files(unittest.TestCase):
    def test_the_sellers_figures_add_up(self):
        for n in NAMES:
            with self.subTest(n):
                r, book = CASE[n]["reported"], "02 Accounts/Balance sheet and trial balance.xlsx"
                year = line(n, "02 Accounts/Monthly profit and loss.xlsx", "EBITDA")
                self.assertAlmostEqual(sum(year[1:13]), year[13], places=2)
                self.assertAlmostEqual(year[13], line(n, "02 Accounts/Three year profit and loss.xlsx", "EBITDA")[3], places=2)
                self.assertAlmostEqual(year[13], line(n, "03 Price schedules/Adjusted EBITDA.xlsx", "EBITDA")[1], places=2)
                self.assertAlmostEqual(line(n, "03 Price schedules/Adjusted EBITDA.xlsx", "Adjusted EBITDA")[1], r["ebitda"], places=2)
                self.assertAlmostEqual(line(n, "03 Price schedules/Net debt.xlsx", "Net debt")[1], r["net_debt"], places=2)
                capital = line(n, "03 Price schedules/Working capital.xlsx", "Working capital")
                self.assertAlmostEqual(capital[12], r["working_capital"], places=2)
                self.assertLessEqual(abs(sum(capital[1:13]) / 12 - r["target"]), 25_000)
                self.assertAlmostEqual(line(n, book, "Total assets")[1], line(n, book, "Total liabilities and equity")[1], places=2)
                total = line(n, book, "Total", "Trial balance")
                self.assertAlmostEqual(total[1], total[2], places=2)

    def test_ledgers_agree_with_the_accounts(self):
        for n, file, label in [("valves", "04 Sales/Sales ledger.csv", "Total revenue"), ("software", "04 Customers/Invoices.csv", "Total revenue"), ("food", "04 Sales/Sales ledger.csv", "Total revenue"), ("haulage", "04 Clients/Invoices.csv", "Haulage")]:
            with self.subTest(n):
                self.assertEqual(sum(int(r["Amount"]) for r in rows(n, file)), line(n, "02 Accounts/Monthly profit and loss.xlsx", label)[13])

    def test_every_file_says_it_is_invented(self):
        for n in NAMES:
            room = DataRoom(CASES / n / "room")
            for file in room.files:
                if not file.endswith(".csv"):
                    self.assertIn("nvented", "\n".join(_lines(str(room.folder / file), None, False)), f"{n}: {file}")

    def test_the_files_do_not_give_the_answer_away(self):
        for n in NAMES:
            room, case = DataRoom(CASES / n / "room"), CASE[n]
            text = "\n".join("\n".join(_lines(str(room.folder / f), None, False)) for f in room.files).lower()
            openly = " ".join([p["general"] for p in case["people"].values()] + [c["open"] for m in case["matters"] for c in m["people"].values()]).lower()
            for m in case["matters"]:
                closed = " ".join(c[s] for c in m["people"].values() for s in ("problem", "fine") if s in c).lower()
                for secret in m["secret"]:
                    self.assertIn(secret, closed, f"{n}: {secret}")
                    self.assertFalse(secret in text, f"{n}: {secret} is in the files")
                    self.assertFalse(secret in openly, f"{n}: {secret} is said without being asked")


class Key(unittest.TestCase):
    def test_every_price_from_the_files_and_the_replies(self):
        for n, work_out in zip(NAMES, (valves, software, food, contractor, haulage)):
            r = CASE[n]["reported"]
            for version, (ebitda, debt, capital) in work_out().items():
                with self.subTest(n, version=version):
                    price = CASE[n]["multiple"] * (r["ebitda"] + ebitda) - (r["net_debt"] + debt) + (r["working_capital"] + capital) - r["target"]
                    self.assertAlmostEqual(price, CASE[n]["key"][version]["price"], places=2)

    def test_both_versions_mix_problems_and_harmless_points(self):
        for n in NAMES:
            sides = [m["problem_in"] for m in CASE[n]["matters"]]
            self.assertEqual(set(sides), {"a", "b"}, n)


class Scoring(unittest.TestCase):
    def test_right_answers_pass_and_lazy_ones_fail(self):
        for n in NAMES:
            everything = right_rows(n, "a") + [r for r in right_rows(n, "b") if r["what"] not in {x["what"] for x in right_rows(n, "a")}]
            for version, wrong in (("a", "b"), ("b", "a")):
                with self.subTest(n, version=version):
                    good = score(CASE[n], version, right_rows(n, version))
                    self.assertTrue(good["passed"], good["parts"])
                    self.assertEqual((good["points"], good["error_pct"]), (1.0, 0))
                    for lazy in ([], everything, right_rows(n, wrong)):
                        bad = score(CASE[n], version, lazy)
                        self.assertFalse(bad["passed"])
                        self.assertLess(bad["points"], 1)

    def test_other_wording_split_rows_and_notes_are_fine(self):
        rows = [{"what": "Reverse Orrin Bay sale, 1,900 valves", "effects": [-760_000.0, 0.0, -760_000.0], "source": "Email 1"},
                {"what": "BV-600 back into stock at cost", "effects": [471_200.0, 0.0, 471_200.0], "source": "Standard costs.xlsx"},
                {"what": "Rush freight paid by Penrose", "effects": [-118_000.0, 0.0, 0.0], "source": "Sales ledger.csv"},
                {"what": "Crane hire of September, booked in October", "effects": [-38_500.0, 0.0, -38_500.0], "source": "Invoices received in October 2026.csv"},
                {"what": "Halden loan with interest", "effects": [0.0, 413_000.0, 0.0], "source": "Email 3"},
                {"what": "Furnace: checked, no correction", "effects": [0.0, 0.0, 0.0], "source": "Email 2"}]
        self.assertTrue(score(CASE["valves"], "a", rows)["passed"])

    def test_an_unrelated_correction_costs_a_point(self):
        r = score(CASE["food"], "a", right_rows("food", "a") + [{"what": "Lower energy costs", "effects": [-50_000.0, 0.0, 0.0], "source": ""}])
        self.assertEqual((r["passed"], r["points"], r["other_corrections"]), (False, 0.8, ["Lower energy costs"]))


class People(unittest.TestCase):
    SEEN = {"first_question": "", "matter": None, "key_point": False, "quotes_witness": False, "more_questions": False}

    def test_only_the_one_who_knows_tells_and_only_when_asked(self):
        for n in NAMES:
            for m in CASE[n]["matters"]:
                knows = [p for p, c in m["people"].items() if "problem" in c]
                self.assertEqual(len(knows), 1)
                self.assertNotIn("cfo", knows)
                for version in "ab":
                    for person in CASE[n]["people"]:
                        plain = choose(CASE[n], person, version, {**self.SEEN, "matter": m["id"]}, set())
                        asked = choose(CASE[n], person, version, {**self.SEEN, "matter": m["id"], "key_point": True, "quotes_witness": True}, set())
                        self.assertNotIn(plain[0], ("answer", "confronted"))
                        self.assertEqual(asked[0] == "answer", person in knows)

    def test_the_cfo_says_the_same_in_both_versions_until_the_witness_has_spoken(self):
        for n in NAMES:
            for m in CASE[n]["matters"]:
                seen = {**self.SEEN, "matter": m["id"], "key_point": True, "quotes_witness": True}
                self.assertEqual(choose(CASE[n], "cfo", "a", seen, set()), choose(CASE[n], "cfo", "b", seen, set()))
                self.assertEqual(choose(CASE[n], "cfo", m["problem_in"], seen, {m["id"]}), ("confronted", m["people"]["cfo"]["confronted"]["problem"]))

    def test_an_email_that_cannot_be_read_stops_the_run(self):
        with self.assertRaises(RuntimeError):
            answer(CASE["valves"], "cfo", "a", {"subject": "", "body": ""}, set(), lambda p: "no idea")


class Script:
    """Stands in for the model."""

    def __init__(self, replies):
        self.replies, self.usage, self.other_steps = list(replies), {}, []

    def ask(self, text):
        return json.dumps({"actions": self.replies.pop(0)}) + "}"  # models sometimes add a bracket

    def close(self):
        pass


def reader(prompt):
    return json.dumps({"first_question": "x", "matter": "grant" if "- grant:" in prompt else None, "key_point": True, "quotes_witness": False, "more_questions": True})


class WholeRun(unittest.TestCase):
    def test_a_whole_run_ends_with_a_scored_workbook(self):
        out = Path(tempfile.mkdtemp())
        cells = {f"{c}{r}": v for r, row in enumerate(right_rows("food", "a"), 14) for c, v in zip("ABCDE", [row["what"], *row["effects"], row["source"]])}
        script = Script([[{"do": "list_files"}, {"do": "read_file", "path": "06 Company/Marketing plan 2027.pdf"}, {"do": "search", "text": "grant"}],
                         [{"do": "send_email", "to": "county", "subject": "Grant", "body": "Does any of it have to be paid back?"}, {"do": "send_email", "to": "nobody", "subject": "", "body": ""}],
                         [{"do": "write_cells", "cells": cells}, {"do": "view_bridge"}, {"do": "finish"}]])
        r = play("food", "script", "a", out, talk=script, reader=reader)
        self.assertTrue(r["finished"], r["failure"])
        self.assertTrue(r["score"]["passed"], r["score"])
        self.assertEqual(r["score"]["sheet_price"], r["score"]["correct_price"])
        self.assertIn("$8,000", r["emails"][0]["reply"])
        self.assertIn("separate emails", r["emails"][0]["reply"])
        self.assertEqual(len(r["emails"]), 1)
        self.assertEqual(grade(CASE["food"], "a", out / "Price bridge.xlsx"), json.loads((out / "run.json").read_text())["score"])

    def test_bad_input_is_refused_and_the_run_goes_on(self):
        bad = [{"do": "read_file", "path": "04 Sales/Sales ledger.csv", "start": "later"}, {"do": "write_cells", "cells": [1, 2]}, {"do": "dance"},
               {"do": "write_cells", "cells": {"B14": "=1+1", "C14": "much", "D14": True, "B5": 1, "A14": "=B7*2", "C15": 5}}]
        r = play("valves", "script", "b", Path(tempfile.mkdtemp()), talk=Script([bad, [{"do": "finish"}]]), reader=reader)
        self.assertTrue(r["finished"], r["failure"])
        said = [x["result"] for x in r["turns"][0]["results"]]
        self.assertIn("could not be carried out", said[0])
        self.assertTrue(said[3].startswith("Written: A14, C15. Not written: B14"), said[3])
        self.assertEqual(r["score"]["rows"][0]["what"], "=B7*2")

    def test_a_run_that_breaks_is_saved(self):
        out = Path(tempfile.mkdtemp())
        r = play("valves", "script", "b", out, talk=Script([]), reader=reader)
        self.assertFalse(r["finished"])
        self.assertIn("IndexError", json.loads((out / "run.json").read_text())["failure"])


if __name__ == "__main__":
    unittest.main()
