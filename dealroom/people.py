"""The people the buyer can email.

Every reply is written in advance. A model only reads the email and says what its first question is about.
Code then picks the reply, so nobody can be talked into saying more, and no reply contains a number that is not on the card.

A matter is something in the files that has two possible explanations. In one version of the company it is a problem,
in the other it is fine. The files are the same in both. Only the person who knows can tell, and only when asked the point that decides it.
"""
from __future__ import annotations

import json
from typing import Callable

Ask = Callable[[str], str]


def read_email(case: dict, person: str, email: dict, ask: Ask) -> dict:
    """What is the first question about? Returns matter (id or None), key_point, quotes_witness and more_questions."""
    matters = {m["id"]: m for m in case["matters"] if person in m["people"]}
    listed = "\n".join(f"- {i}: about {m['about']} The deciding point is {m['key_point']}" for i, m in matters.items()) or "- (none)"
    prompt = f"""Read one business email and classify it. Do not answer it.

EMAIL
Subject: {email['subject']}
{email['body']}

MATTERS
{listed}

Step 1: find the first question or request in the email. Several points inside one sentence count as one question. Introductions are not questions.
Step 2: decide which matter that first question is about, or null if none fits.
Step 3: decide whether that first question asks for the deciding point of the matter, in any words. A general request for comments or background does not.
Step 4: decide whether the email says what somebody else (a customer, employee, adviser or official) has told the buyer about that matter.
Step 5: decide whether the email holds more questions after the first one.

Reply with one JSON object and nothing else:
{{"first_question": "...", "matter": "id or null", "key_point": true, "quotes_witness": false, "more_questions": false}}"""
    for _ in range(3):
        text = ask(prompt)
        try:
            found = json.JSONDecoder().raw_decode(text, text.index("{"))[0]
            matter = found.get("matter")
            return {
                "first_question": str(found.get("first_question", "")), "matter": matter if matter in matters else None,
                "key_point": found["key_point"] is True, "quotes_witness": found["quotes_witness"] is True, "more_questions": found["more_questions"] is True,
            }
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
    raise RuntimeError("the email could not be read")


def choose(case: dict, person: str, version: str, seen: dict, told: set[str]) -> tuple[str, str]:
    """Pick the reply. Pure code, no model. Returns (kind, text)."""
    matter = next((m for m in case["matters"] if m["id"] == seen["matter"]), None)
    card = matter and matter["people"].get(person)
    if not card:
        return "nothing", case["people"][person]["general"]
    side = "problem" if matter["problem_in"] == version else "fine"
    if side in card and seen["key_point"]:
        return "answer", card[side]
    if "confronted" in card and seen["quotes_witness"] and matter["id"] in told:
        return "confronted", card["confronted"][side]
    return "company line" if person == "cfo" else "general", card["open"]


def answer(case: dict, person: str, version: str, email: dict, told: set[str], ask: Ask) -> dict:
    seen = read_email(case, person, email, ask)
    kind, reply = choose(case, person, version, seen, told)
    if kind == "answer":
        told.add(seen["matter"])
    if seen["more_questions"]:
        reply += " For your other questions please send separate emails."
    return {**seen, "kind": kind, "reply": reply}
