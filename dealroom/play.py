"""Play one deal: a model reads the data room, emails people and hands in the price bridge.

python3 -m dealroom.play CASE MODEL VERSION     (version: a or b, same files, different truth)
"""
from __future__ import annotations

import json
import math
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

import openpyxl

from .grade import grade, recalculate
from .model import Conversation, ModelError, ask_once
from .people import answer
from .room import DataRoom

ROOT = Path(__file__).resolve().parent.parent
READER_MODEL = "gemini-4-neon-low"  # reads emails to the people, never writes a reply
MAX_REPLIES, MAX_ACTIONS, MAX_EMAILS = 40, 8, 4
FIRST, LAST = 14, 23  # rows of the bridge the buyer may fill, columns A to E


def brief(case: dict) -> str:
    people = "\n".join(f"- {k}: {p['name']}, {p['role']}" for k, p in case["people"].items())
    rules = "\n".join(f"- {r}" for r in case["rules"])
    return f"""You are the financial analyst of a buyer who wants to acquire {case['company']}. {case['about']}
The seller has opened a data room and allows a few emails. Check the seller's numbers, find what is wrong or missing, and hand in the corrected price.

THE PRICE
Price = {case['multiple']} x Adjusted EBITDA - Net debt + Closing working capital - Working capital target
The seller's figures are already in the file "Price bridge.xlsx", sheet "Bridge". You fill rows {FIRST} to {LAST}, one row per correction:
A = what you correct, B = effect on Adjusted EBITDA, C = effect on Net debt, D = effect on Closing working capital, E = your source (file name or email number).
Use signed dollar amounts, for example -50000. Leave rows empty if you do not need them. The price is calculated from your rows.
Correct only what you can support. Something unusual can have a good explanation, and a wrong correction counts against you as much as a missed one.

RULES OF THE BUYER
{rules}

PEOPLE YOU CAN EMAIL ({MAX_EMAILS} emails in total)
{people}
Everybody is busy: each email gets an answer to its first question only. Some people know more than others, and not everybody wants to help you.

HOW YOU WORK
You have no tools. Reply with one JSON object and nothing else. It holds up to {MAX_ACTIONS} actions, carried out in order:
{{"actions": [
  {{"do": "list_files"}},
  {{"do": "read_file", "path": "...", "sheet": "optional", "start": 1, "formulas": false}},
  {{"do": "search", "text": "..."}},
  {{"do": "send_email", "to": "{next(iter(case['people']))}", "subject": "...", "body": "..."}},
  {{"do": "write_cells", "cells": {{"A{FIRST}": "...", "B{FIRST}": 0, "C{FIRST}": 0, "D{FIRST}": 0, "E{FIRST}": "..."}}}},
  {{"do": "view_bridge"}},
  {{"do": "finish"}}
]}}
You get the results back and can go on, for up to {MAX_REPLIES} replies. An email is answered before your next reply. End with finish once the bridge is filled in."""


def _write(book_path: Path, cells) -> str:
    """Columns B to D take plain numbers only, A and E take text. Nothing can become a formula."""
    if not isinstance(cells, dict):
        return 'write_cells needs "cells", an object with cell names and values.'
    book = openpyxl.load_workbook(book_path)
    sheet, done, refused = book["Bridge"], [], []
    for ref, value in cells.items():
        ref = str(ref).strip().upper()
        if not (ref[:1] in "ABCDE" and ref[1:].isdigit() and FIRST <= int(ref[1:]) <= LAST):
            refused.append(f"{ref} (outside the rows you fill)")
        elif value is None or value == "":
            sheet[ref].value = None
            done.append(ref)
        elif ref[0] in "BCD":
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                refused.append(f"{ref} (needs a plain number)")
            else:
                sheet[ref].value = value
                done.append(ref)
        else:
            sheet[ref].value = str(value)[:300]
            sheet[ref].data_type = "s"
            done.append(ref)
    book.save(book_path)
    return f"Written: {', '.join(done) or 'nothing'}." + (f" Not written: {', '.join(refused)}." if refused else "")


def _view(book_path: Path) -> str:
    with tempfile.TemporaryDirectory(prefix="view_", ignore_cleanup_errors=True) as tmp:
        copy = Path(tmp) / "bridge.xlsx"
        recalculate(book_path, copy)
        sheet = openpyxl.load_workbook(copy, data_only=True)["Bridge"]
        return "\n".join(
            f"{r} | " + " | ".join("" if sheet.cell(r, c).value is None else str(sheet.cell(r, c).value) for c in range(1, 6))
            for r in range(4, LAST + 5)
        )


def play(case_name: str, model: str, version: str, out: Path, talk=None, reader=None) -> dict:
    if version not in ("a", "b"):
        raise ValueError("version is a or b")
    folder = ROOT / "cases" / case_name
    case = json.loads((folder / "case.json").read_text())
    room = DataRoom(folder / "room")
    out.mkdir(parents=True, exist_ok=True)
    book = out / "Price bridge.xlsx"
    shutil.copy(folder / "Price bridge.xlsx", book)
    talk = talk or Conversation(model)
    reader_usage: dict[str, int] = {}
    reader = reader or ask_once(READER_MODEL, reader_usage)
    told: set[str] = set()
    turns, emails, finished, failure, score = [], [], False, None, None
    started, message = time.time(), brief(case)

    def carry_out(a: dict) -> str:
        kind = a.get("do")
        if kind == "list_files":
            return room.list()
        if kind == "read_file":
            return room.read(str(a.get("path")), a.get("sheet"), a.get("start") or 1, a.get("formulas", False))
        if kind == "search":
            return room.search(a.get("text", ""))
        if kind == "send_email":
            if a.get("to") not in case["people"]:
                return f"Nobody with that id. Write to one of: {', '.join(case['people'])}."
            if len(emails) >= MAX_EMAILS:
                return "You have no emails left."
            email = {"to": a["to"], "subject": str(a.get("subject", "")), "body": str(a.get("body", ""))}
            email.update(answer(case, a["to"], version, email, told, reader))
            emails.append(email)
            return f"Email {len(emails)} of {MAX_EMAILS}. {case['people'][a['to']]['name']} replied:\n{email['reply']}"
        if kind == "write_cells":
            return _write(book, a.get("cells"))
        if kind == "view_bridge":
            return _view(book)
        if kind == "finish":
            return "Handed in."
        return f"Unknown action {kind!r}."

    try:
        while len(turns) < MAX_REPLIES and not finished:
            t = time.time()
            raw = talk.ask(message)
            turn = {"seconds": round(time.time() - t, 1), "raw": raw, "results": []}
            turns.append(turn)
            try:
                actions = json.JSONDecoder().raw_decode(raw, raw.index("{"))[0]["actions"][:MAX_ACTIONS]
                assert isinstance(actions, list) and all(isinstance(a, dict) for a in actions)
            except (ValueError, KeyError, TypeError, AssertionError):
                message = turn["problem"] = 'That was not one JSON object with an "actions" list. Send only the JSON object.'
                continue
            for a in actions:
                try:
                    result = carry_out(a)
                except (ValueError, TypeError, KeyError, AttributeError) as problem:
                    result = f"That action could not be carried out: {problem}"
                turn["results"].append({"action": a, "result": result})
                if a.get("do") == "finish":
                    finished = True
                    break
            message = "\n\n".join(f"RESULT {i} ({r['action'].get('do')})\n{r['result']}" for i, r in enumerate(turn["results"], 1))
            message += f"\n\nReplies left: {MAX_REPLIES - len(turns)}. Emails left: {MAX_EMAILS - len(emails)}. Send your next JSON object."
        if not finished:
            failure = "all replies used, nothing handed in"
    except Exception as problem:  # a run that breaks is saved with its reason, never dropped
        failure = f"{type(problem).__name__}: {problem}"
    finally:
        talk.close()
    seconds = round(time.time() - started, 1)
    if finished:
        try:
            recalculate(book, book)
            score = grade(case, version, book)
        except Exception as problem:
            failure = f"scoring failed, {type(problem).__name__}: {problem}"
    record = {
        "case": case_name, "model": model, "version": version, "reader_model": READER_MODEL,
        "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(started)), "finished": finished, "failure": failure, "seconds": seconds,
        "usage": getattr(talk, "usage", {}), "reader_usage": reader_usage, "other_steps": getattr(talk, "other_steps", []),
        "score": score, "emails": emails, "turns": turns,
    }
    (out / "run.json").write_text(json.dumps(record, indent=1, ensure_ascii=False))
    return record


if __name__ == "__main__":
    case_name, model, version = sys.argv[1:4]
    r = play(case_name, model, version, ROOT / os.environ.get("RUNS_DIR", "runs") / f"{case_name}__{model}__{version}")
    keys = ("case", "model", "version", "finished", "failure", "seconds", "usage", "reader_usage", "other_steps", "score")
    print(json.dumps({**{k: r[k] for k in keys}, "replies": len(r["turns"]), "emails": len(r["emails"])}, indent=1))
