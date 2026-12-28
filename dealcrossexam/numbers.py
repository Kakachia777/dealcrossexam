"""Universal numeric and quantity parser for Layer 1 challenges and Layer 3 grounding."""

from __future__ import annotations

import re
from dataclasses import dataclass

# Document/schedule identifiers whose embedded numerals are labels, not financial figures.
# Uses alphanumeric boundaries so snake_case slugs like "q4_inventory_build" are stripped too.
DOC_CODE_RE = re.compile(
    r"(?<![a-zA-Z0-9$])(?:"
    r"qoe[- ]?\d{1,2}|"
    r"row\s+\d{1,3}|"
    r"section\s+\d{1,2}(?:\.\d{1,2})?|"
    r"contract[- ]?\d{1,3}|"
    r"ar[- ]?aging[- ]?\d{1,2}|"
    r"bs[- ]?note[- ]?\d{1,2}|"
    r"bs[- ]?\d{1,2}|"
    r"ops[- ]?log[- ]?\d{1,2}|"
    r"batch\s+[a-z][- ]?\d{1,4}|"
    r"b-\d{1,4}|"
    r"po[- ]?\d{1,5}|"
    r"exhibit\s+[a-z]|"
    r"state\s+[012]|"
    r"q[1-4]|"
    r"h[12]|"
    r"fy\s*20[0-3]\d|"
    r"20[0-3]\d"
    r")(?![a-zA-Z0-9])",
    re.IGNORECASE,
)

# Mixed numbers like "one and a half million" or "two and a half percent".
MIXED_HALF_RE = re.compile(
    r"\b(?P<whole>one|two|three|four|five|six|seven|eight|nine|ten|\d+)\s+and\s+a\s+half\s+"
    r"(?P<unit>thousand|million|billion|grand|mil|percent|pct)\b",
    re.IGNORECASE,
)

# Fraction-scale expressions such as "half a million", "quarter million", "half a percent".
FRACTION_SCALE_RE = re.compile(
    r"\b(?:a\s+)?(?P<frac>half|quarter|three[- ]quarters?)\s+(?:a\s+|of\s+a\s+)?"
    r"(?P<scale>thousand|million|billion|grand|mil|percent|pct)\b",
    re.IGNORECASE,
)

DIGIT_NUM_RE = re.compile(
    r"(?<![a-zA-Z0-9_])"
    r"(?P<curr>\$|USD\s*|EUR\s*|GBP\s*)?"
    r"(?P<num>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?|\.\d+)"
    r"\s*(?P<suffix>%|percentage\s+points?|percent|pct|basis\s+points?|bps|thousand|million|billion|grand|mm\b|mil\b|bn\b|[kmbx](?=\b))?",
    re.IGNORECASE,
)

UNITS: dict[str, int] = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
}

TENS: dict[str, int] = {
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
}

SCALES: dict[str, float] = {
    "hundred": 100.0,
    "thousand": 1_000.0,
    "grand": 1_000.0,
    "k": 1_000.0,
    "million": 1_000_000.0,
    "mil": 1_000_000.0,
    "mm": 1_000_000.0,
    "billion": 1_000_000_000.0,
    "bn": 1_000_000_000.0,
}

SUFFIX_MULT: dict[str, float] = {
    "k": 1_000.0,
    "thousand": 1_000.0,
    "grand": 1_000.0,
    "m": 1_000_000.0,
    "mm": 1_000_000.0,
    "mil": 1_000_000.0,
    "million": 1_000_000.0,
    "b": 1_000_000_000.0,
    "bn": 1_000_000_000.0,
    "billion": 1_000_000_000.0,
}

ALL_NUM_WORDS = set(UNITS) | set(TENS) | set(SCALES) | {"a"}


@dataclass(frozen=True)
class ParsedNumber:
    raw: str
    value: float
    kind: str  # "percent", "multiple", or "number"


def strip_doc_codes(text: str) -> str:
    return DOC_CODE_RE.sub(lambda m: " " * len(m.group(0)), text)


def _parse_word_sequence(tokens: list[str]) -> float | None:
    if not tokens or tokens == ["a"]:
        return None
    total = 0.0
    current = 0.0
    saw_value = False
    for tok in tokens:
        if tok == "and":
            continue
        if tok == "a":
            if current == 0.0:
                current = 1.0
            continue
        if tok in UNITS:
            current += UNITS[tok]
            saw_value = True
        elif tok in TENS:
            current += TENS[tok]
            saw_value = True
        elif tok == "hundred":
            current = (current if current > 0 else 1.0) * 100.0
            saw_value = True
        elif tok in SCALES and tok != "hundred":
            scale = SCALES[tok]
            total += (current if current > 0 else 1.0) * scale
            current = 0.0
            saw_value = True
        else:
            return None
    if not saw_value:
        return None
    return total + current


def extract_numbers(text: str) -> list[ParsedNumber]:
    """Extract digit numbers, scaled amounts, fraction-scales, basis points, and English
    number words in left-to-right text order."""
    cleaned = strip_doc_codes(text)
    positioned: list[tuple[int, ParsedNumber]] = []

    # 1. Mixed numbers such as "one and a half million" or "two and a half percent".
    def _consume_mixed(match: re.Match[str]) -> str:
        whole_tok = match.group("whole").lower()
        whole_val = float(UNITS[whole_tok]) if whole_tok in UNITS else float(whole_tok)
        val = whole_val + 0.5
        unit = match.group("unit").lower()
        if unit in ("percent", "pct"):
            positioned.append((match.start(), ParsedNumber(raw=match.group(0), value=val, kind="percent")))
        else:
            positioned.append((match.start(), ParsedNumber(raw=match.group(0), value=val * SCALES[unit], kind="number")))
        return " " * len(match.group(0))

    cleaned = MIXED_HALF_RE.sub(_consume_mixed, cleaned)

    # 2. Fraction-scale expressions such as "half a million", "quarter million", "half a percent".
    def _consume_frac(match: re.Match[str]) -> str:
        frac = match.group("frac").lower().replace("-", " ")
        scale_tok = match.group("scale").lower()
        mult = 0.5 if frac == "half" else (0.25 if frac == "quarter" else 0.75)
        if scale_tok in ("percent", "pct"):
            positioned.append((match.start(), ParsedNumber(raw=match.group(0), value=mult, kind="percent")))
        else:
            positioned.append((match.start(), ParsedNumber(raw=match.group(0), value=mult * SCALES[scale_tok], kind="number")))
        return " " * len(match.group(0))

    cleaned = FRACTION_SCALE_RE.sub(_consume_frac, cleaned)

    # 3. Digit numbers with optional $, commas, decimals, and scale/percent/bps suffixes.
    def _consume_digit(match: re.Match[str]) -> str:
        num_str = match.group("num").replace(",", "")
        val = float(num_str)
        suf = re.sub(r"\s+", " ", (match.group("suffix") or "").strip().lower())
        if suf in ("%", "percent", "pct", "percentage point", "percentage points"):
            positioned.append((match.start(), ParsedNumber(raw=match.group(0), value=val, kind="percent")))
        elif suf in ("bps", "basis point", "basis points"):
            positioned.append((match.start(), ParsedNumber(raw=match.group(0), value=val / 100.0, kind="percent")))
        elif suf == "x":
            positioned.append((match.start(), ParsedNumber(raw=match.group(0), value=val, kind="multiple")))
        elif suf in SUFFIX_MULT:
            positioned.append((match.start(), ParsedNumber(raw=match.group(0), value=val * SUFFIX_MULT[suf], kind="number")))
        else:
            positioned.append((match.start(), ParsedNumber(raw=match.group(0), value=val, kind="number")))
        return " " * len(match.group(0))

    cleaned = DIGIT_NUM_RE.sub(_consume_digit, cleaned)

    # 4. English spelled-out numbers ("three hundred ten thousand", "four percent", "ninety five grand").
    word_matches = list(re.finditer(r"[a-z]+", cleaned.lower()))
    word_tokens = [m.group(0) for m in word_matches]
    i = 0
    n = len(word_tokens)
    while i < n:
        tok = word_tokens[i]
        starts_num = (
            tok in UNITS
            or tok in TENS
            or (tok == "a" and i + 1 < n and word_tokens[i + 1] in ("hundred", "thousand", "million", "billion", "grand"))
        )
        if starts_num:
            pos = word_matches[i].start()
            j = i
            seq: list[str] = []
            while j < n and (word_tokens[j] in ALL_NUM_WORDS or (word_tokens[j] == "and" and seq)):
                if word_tokens[j] == "a" and seq:
                    break
                if word_tokens[j] in ("k", "mm", "mil", "bn") and not seq:
                    break
                seq.append(word_tokens[j])
                j += 1
            while seq and seq[-1] in ("and", "a"):
                seq.pop()
                j -= 1
            next_tok = word_tokens[j] if j < n else ""
            next_two = " ".join(word_tokens[j : j + 2]) if j + 1 < n else next_tok
            if (
                len(seq) == 1
                and seq[0] == "one"
                and next_tok not in ("percent", "pct", "bps", "dollar", "dollars", "year", "years", "quarter", "quarters")
                and next_two not in ("percentage point", "percentage points", "basis point", "basis points")
            ):
                i = max(i + 1, j)
                continue
            val = _parse_word_sequence(seq)
            if val is not None:
                if next_tok in ("percent", "pct"):
                    positioned.append((pos, ParsedNumber(raw=" ".join(seq + [next_tok]), value=val, kind="percent")))
                    i = j + 1
                elif next_two in ("percentage point", "percentage points"):
                    positioned.append((pos, ParsedNumber(raw=" ".join(seq + word_tokens[j : j + 2]), value=val, kind="percent")))
                    i = j + 2
                elif next_tok == "bps":
                    positioned.append((pos, ParsedNumber(raw=" ".join(seq + [next_tok]), value=val / 100.0, kind="percent")))
                    i = j + 1
                elif next_two in ("basis point", "basis points"):
                    positioned.append((pos, ParsedNumber(raw=" ".join(seq + word_tokens[j : j + 2]), value=val / 100.0, kind="percent")))
                    i = j + 2
                else:
                    positioned.append((pos, ParsedNumber(raw=" ".join(seq), value=val, kind="number")))
                    i = j
                continue
        i += 1

    positioned.sort(key=lambda item: item[0])
    return [p for _, p in positioned]


def has_number_near(
    numbers: list[ParsedNumber],
    target: float,
    *,
    kind: str | None = None,
    rel_tol: float = 0.02,
) -> bool:
    for p in numbers:
        if kind is not None and p.kind != kind:
            continue
        if target == 0.0:
            if abs(p.value) <= 1e-6:
                return True
        elif abs(p.value - target) / abs(target) <= rel_tol:
            return True
    return False
