"""Does the model that reads the emails understand them? It calls the model, so it is not part of the normal tests.

python3 -m tests.check_reader      reads every email in emails.json once and writes reader_check.json
"""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from dealroom.model import ask_once
from dealroom.people import read_email
from dealroom.play import READER_MODEL, ROOT

HERE = Path(__file__).resolve().parent


def check(email: dict) -> dict:
    case = json.loads((ROOT / "cases" / email["case"] / "case.json").read_text())
    try:
        got = read_email(case, email["to"], email, ask_once(READER_MODEL))
    except Exception as problem:
        return {**email, "got": None, "wrong": [f"{type(problem).__name__}: {problem}"]}
    wrong = [k for k in ("matter", "key_point", "quotes_witness") if (k == "matter" or email[k] is not None) and got[k] != email[k]]
    return {**email, "got": got, "wrong": wrong}


if __name__ == "__main__":
    emails = json.loads((HERE / "emails.json").read_text())
    with ThreadPoolExecutor(5) as pool:
        done = list(pool.map(check, emails))
    (HERE / "reader_check.json").write_text(json.dumps({"model": READER_MODEL, "emails": done}, indent=1, ensure_ascii=False) + "\n")
    for d in done:
        if d["wrong"]:
            print(d["case"], d["to"], "|", d["body"], "| wrong:", d["wrong"], "| got:", d["got"])
    print(f"{sum(not d['wrong'] for d in done)} of {len(done)} emails read as written down in advance")
