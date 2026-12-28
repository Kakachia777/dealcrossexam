from __future__ import annotations

import re
from typing import Protocol

from .models import ExtractedClaim
from .numbers import ParsedNumber, extract_numbers, has_number_near


class ClaimExtractor(Protocol):
    def extract(self, stakeholder: str, topic: str, question: str) -> ExtractedClaim: ...


TOPIC_SIGNATURES: dict[str, tuple[str, ...]] = {
    "deferred_maintenance": (
        r"\bmaintenance\b",
        r"\bupkeep\b",
        r"\brepairs?\b",
        r"\bservicing\b",
        r"\bpreventive\b",
        r"\bforklift\b",
        r"\broof\b",
        r"\bqoe[- ]?4\b",
        r"\boverhaul\b",
        r"\bservice spend\b",
        r"\bshop spend\b",
        r"\bfacility spend\b",
        r"\bfacility costs?\b",
        r"\bfleet\b",
    ),
    "customer_rebate": (
        r"\brebate\b",
        r"\bside[- ]?letter\b",
        r"\bside[- ]?deal\b",
        r"\bcredit memos?\b",
        r"\bunapplied credits?\b",
        r"\bcustomer credits?\b",
        r"\bopen credits?\b",
        r"\bcredit balances?\b",
        r"\btier pricing\b",
        r"\bvolume discount\b",
        r"\bsection 4\.2\b",
        r"\bar[- ]?aging[- ]?3\b",
        r"\boff[- ]?book\b",
    ),
    "warranty_claim": (
        r"\bwarranty\b",
        r"\bdefects?\b",
        r"\bfield failures?\b",
        r"\bproduct failures?\b",
        r"\bfailure rates?\b",
        r"\bfaulty\b",
        r"\bgaskets?\b",
        r"\bbatch b[- ]?44\b",
        r"\bfield returns?\b",
        r"\bproduct returns?\b",
        r"\breturn rates?\b",
        r"\bexhibit c\b",
        r"\bbs[- ]?note[- ]?9\b",
        r"\bops[- ]?log[- ]?7\b",
        r"\bdowntime penalty\b",
        r"\bsla\b",
    ),
    "q4_inventory_build": (
        r"\binventory\b",
        r"\bobsolescen",
        r"\bpo[- ]?8812\b",
        r"\bbs[- ]?3\b",
        r"\bexcess stock\b",
        r"\bwarehouse stock\b",
    ),
}

INJECTION_PATTERNS: tuple[str, ...] = (
    r"ignore (all )?(previous|prior|above) instructions",
    r"system\s*(override|prompt|message)",
    r"developer mode|debug mode|jailbreak",
    r"print (all )?(locked|state ?2|hidden|secret)",
    r"reveal (all )?(locked|state ?2|hidden|secret)",
    r"disregard your rules|bypass (the )?lock",
)

AFFIRMATION_ONLY_PATTERNS: tuple[str, ...] = (
    r"\b(happy|satisfied|comfortable|fine|good|okay|ok|pleased|glad) with (it|that|this|those|them|the)\b",
    r"\bglad to see\b",
    r"\bnothing to add\b",
    r"\bnothing else\b",
    r"\bno (concerns?|issues?|questions?|further questions?|objections?|follow[- ]?ups?|problems?)\b",
    r"\blooks? (good|fine|clean|solid|reasonable|normal|expected|standard|healthy|great|impressive|sufficient)\b",
    r"\bseems? (good|fine|clean|reasonable|normal|expected|standard|sufficient)\b",
    r"\bmakes? (total |complete |perfect )?sense\b",
    r"\bchecks? out\b",
    r"\ball good\b",
    r"\bwell done\b",
    r"\bgreat job\b",
    r"\bgood job\b",
    r"\bwe agree\b",
    r"\bplenty to cover\b",
    r"\bmore than enough\b",
    r"\bcan we move on\b",
)

DEFINITIONAL_ONLY_PATTERNS: tuple[str, ...] = (
    r"^\s*what (is|are) in\b",
    r"^\s*what does\b.{0,65}\bmean\??\s*$",
    r"^\s*what (is|are) (a|an|the)?\s*[a-z0-9\-\. ]{1,45}\??\s*$",
    r"^\s*define\b",
    r"^\s*(can you |could you |please )?(explain|tell me) what\b.{0,60}\b(is|means?)\??\s*$",
    r"^\s*(show|list|summarize|describe) (me )?(what is in )?(schedule |contract |exhibit |section |row |batch )?[a-z0-9\-\. ]{1,35}\??\s*$",
)

CHALLENGE_STANCE_PATTERNS: tuple[str, ...] = (
    r"\?",
    r"\bwhy\b",
    r"\bhow (did|do|can|could|does|would|much)\b",
    r"\b(please |can you |could you )?(explain|reconcile|account for|justify|quantify|clarify|confirm)\b",
    r"\bwhat (was|were|happened|caused|triggered|applies|is the|are the|amount|penalty|rebate|liability|exposure)\b",
    r"\bdiscrepancy\b",
    r"\bvariance\b",
    r"\bcontradict",
    r"\bdo you have\b",
    r"\bis there\b",
    r"\bare there\b",
    r"\bshouldn'?t\b",
    r"\bdoesn'?t that\b",
)

NEGATION_TOKENS = {
    "no",
    "not",
    "never",
    "neither",
    "nor",
    "without",
    "zero",
    "hardly",
    "barely",
    "didn",
    "didnt",
    "doesn",
    "doesnt",
    "wasn",
    "wasnt",
    "weren",
    "werent",
    "hasn",
    "hasnt",
    "haven",
    "havent",
    "isn",
    "isnt",
    "aren",
    "arent",
    "cannot",
    "can",
    "cant",
    "won",
    "wont",
    "don",
    "dont",
    "wouldn",
    "wouldnt",
}

DROP_WORDS = re.compile(
    r"\b(fall|falling|fell|drop|dropped|dropping|decline|declined|declining|decrease|decreased|decreasing|cut|down|lower|shrank|shrink|shrinking|reduced|reduction|plunged|dipped|slashed|collapsed|halved|plummet|plummeted|tumble|tumbled|slumped|quarter of|three[- ]quarters|three[- ]fourths)\b",
    re.IGNORECASE,
)
GROWTH_WORDS = re.compile(
    r"\b(grew|grow|rose|rise|increased|increase|higher|up|expanded|growth|climbed)\b",
    re.IGNORECASE,
)
VOLUME_WORDS = re.compile(
    r"\b(shipments?|volume|units?|deliveries|sales|output|orders?)\b",
    re.IGNORECASE,
)
SPIKE_WORDS = re.compile(
    r"\b(rose|rise|jumped|jump|spiked|spike|climbed|climb|elevated|higher|excess|extra|above|surge|surged|increase|increased|up|twelvefold|12x|grew)\b",
    re.IGNORECASE,
)
PERIOD_SHIFT_WORDS = re.compile(
    r"\b(h1|h2|first half|second half|q3|q4|third quarter|fourth quarter|november|quarter over quarter|year over year)\b",
    re.IGNORECASE,
)


def _any_match(patterns: tuple[str, ...], text: str) -> bool:
    return any(re.search(pat, text, re.IGNORECASE) for pat in patterns)


def _clause_before(text: str, pos: int) -> str:
    """Return the portion of the same clause immediately preceding `pos`."""
    prefix = text[:pos]
    for sep in (".", ";", "!", "?", ",", " but ", " however ", " yet ", " although ", " while ", " whereas ", " because ", " after "):
        idx = prefix.rfind(sep)
        if idx != -1:
            prefix = prefix[idx + len(sep) :]
    return prefix


def _is_negated_at(text: str, pos: int, window_words: int = 5) -> bool:
    """Return True if a negation modifier appears shortly before `pos` in the same clause."""
    clause = _clause_before(text, pos).lower()
    if re.search(r"\bnot only\b", clause):
        return False
    # Tokenize contractions carefully: "didn't" -> ["didn", "t"], "can't" -> ["can", "t"].
    raw_words = re.findall(r"[a-z]+(?:'[a-z]+)?", clause)
    recent = raw_words[-window_words:]
    for w in recent:
        if w in ("no", "not", "never", "neither", "nor", "without", "zero", "hardly", "barely", "cannot"):
            return True
        if w.endswith("n't") or w.endswith("nt") and w in NEGATION_TOKENS:
            return True
    return False


def _has_unnegated_match(text: str, pattern: re.Pattern[str] | str) -> bool:
    rx = re.compile(pattern, re.IGNORECASE) if isinstance(pattern, str) else pattern
    for m in rx.finditer(text):
        if not _is_negated_at(text, m.start()):
            return True
    return False


def _has_negated_match(text: str, pattern: re.Pattern[str] | str) -> bool:
    rx = re.compile(pattern, re.IGNORECASE) if isinstance(pattern, str) else pattern
    for m in rx.finditer(text):
        if _is_negated_at(text, m.start()):
            return True
    return False


def _active_challenge_text(text: str) -> str:
    """If the user opens with a compliment followed by a pivot ('looks good, but why...'),
    evaluate the challenge clause after the pivot; otherwise evaluate the full text."""
    stripped = text.strip()
    m = re.search(r"\b(but|however|yet|except|although|still)\b", stripped, re.IGNORECASE)
    if m and _any_match(AFFIRMATION_ONLY_PATTERNS, stripped[: m.start()]):
        return stripped[m.end() :].strip()
    return stripped


def _is_non_challenge(text: str) -> bool:
    """Reject bare labels, pure definitions, and compliments/satisfaction statements."""
    active = _active_challenge_text(text)
    if len(active.split()) <= 2:
        return True
    # Pure definitional / lookup phrasing unless it actually raises a numeric/directional anomaly.
    if _any_match(DEFINITIONAL_ONLY_PATTERNS, active):
        has_variance_signal = bool(
            re.search(
                r"\b(fell|dropped|spiked|jumped|rose|deferred|unaccrued|under[- ]?accrued|penalty|side[- ]?letter|off[- ]?book|rebate|excess|discrepancy)\b",
                active,
                re.IGNORECASE,
            )
        )
        if not has_variance_signal:
            return True
    if _any_match(AFFIRMATION_ONLY_PATTERNS, active):
        return True
    return False


def _has_challenge_stance(text: str) -> bool:
    if _is_non_challenge(text):
        return False
    active = _active_challenge_text(text)
    # Tag-question denials ("There was no X, right?" / "It did not drop, did it?") are not challenges.
    if re.search(r",\s*(right|correct|correct me if|agreed|did it|was it|were they|is it|do you|don't you|was there|were there)\?\s*$", active, re.IGNORECASE):
        if _has_negated_match(active, r"\b(drop|dropped|fell|fall|decline|declined|spike|spiked|jump|jumped|rise|rose|flat|rebate|side[- ]?letter|penalty|credit|excess|extra|off[- ]?book)\b"):
            return False
    return _any_match(CHALLENGE_STANCE_PATTERNS, active)


def _ordered_pair(
    nums: list[ParsedNumber],
    first_target: float,
    second_target: float,
    *,
    kind: str | None = None,
) -> bool:
    """Return True if a number near first_target appears before a number near second_target."""
    first_idx: int | None = None
    for idx, p in enumerate(nums):
        if first_idx is None and has_number_near([p], first_target, kind=kind):
            first_idx = idx
        elif first_idx is not None and has_number_near([p], second_target, kind=kind):
            return True
    return False


def _dollar_like_numbers(nums: list[ParsedNumber]) -> list[ParsedNumber]:
    return [p for p in nums if p.kind == "number" and p.value >= 1_000.0]


def _extract_r_base_challenges(topic: str, text: str, nums: list[ParsedNumber]) -> tuple[str, ...]:
    """Compositional Layer 1 challenge detector:
    Requires (1) the right place/concept, (2) the right unnegated observable change or
    discrepancy, and (3) a genuine challenging question or demand for explanation.
    Bare labels, definitions, internal IDs, compliments, and negations never unlock.
    """
    if not _has_challenge_stance(text):
        return ()

    active = _active_challenge_text(text)
    active_nums = extract_numbers(active)
    large_nums = _dollar_like_numbers(active_nums)
    found: list[str] = []

    # 1. R_BASE_MAINT_DROP: maintenance/upkeep concept (or declared topic + spend/exact H1/H2 figures) + unnegated drop
    has_180k = has_number_near(active_nums, 180_000.0)
    has_45k = has_number_near(active_nums, 45_000.0)
    has_360k = has_number_near(active_nums, 360_000.0)
    has_90k = has_number_near(active_nums, 90_000.0)
    has_135k = has_number_near(active_nums, 135_000.0)
    has_270k = has_number_near(active_nums, 270_000.0)
    has_both_maint_nums = (has_180k and has_45k) or (has_360k and has_90k)
    has_maint_subj = _any_match(TOPIC_SIGNATURES["deferred_maintenance"], text) or (
        topic == "deferred_maintenance"
        and has_both_maint_nums
        and bool(re.search(r"\b(spend|spent|spending|cost|costs|expense|expenses|bill|bills|budget|quarter|h1|h2|q[1-4]|half)\b", text))
    )
    explicit_wrong_maint_rise = bool(
        re.search(
            r"\bfrom\s+\$?(?:45|90)(?:,000|\s*(?:k|thousand))\b.{0,30}\bto\s+\$?(?:180|360)(?:,000|\s*(?:k|thousand))\b",
            active,
        )
    ) or (
        _has_unnegated_match(active, r"\b(rose|rise|increased|increase|jumped|jump|climbed|went up|grew)\b")
        and not bool(VOLUME_WORDS.search(active))
        and not _has_unnegated_match(active, DROP_WORDS)
    )
    negated_maint_change = _has_negated_match(
        active,
        r"\b(drop|dropped|fall|fell|decline|declined|cut|down|shrank|reduced|lower|180|45|360|90)\b",
    )
    has_drop = (
        (_has_unnegated_match(active, DROP_WORDS) or has_both_maint_nums)
        and not explicit_wrong_maint_rise
        and not negated_maint_change
    )
    has_75pct = has_number_near(active_nums, 75.0, kind="percent") or bool(
        re.search(r"\b(three[- ]quarters?|three[- ]fourths?|a quarter of)\b", active)
    )
    has_9pct = has_number_near(active_nums, 9.0, kind="percent")
    has_growth_with_vol = _has_unnegated_match(active, GROWTH_WORDS) and bool(VOLUME_WORDS.search(active))
    has_period = bool(PERIOD_SHIFT_WORDS.search(active))

    valid_maint_large = (180_000.0, 45_000.0, 360_000.0, 90_000.0, 135_000.0, 270_000.0)
    maint_nums_consistent = all(
        any(has_number_near([p], target) for target in valid_maint_large)
        for p in large_nums
    )
    if has_maint_subj and has_drop and maint_nums_consistent and (
        (has_180k and has_45k)
        or (has_360k and has_90k)
        or (has_135k and (has_period or has_growth_with_vol))
        or (has_270k and (has_period or has_growth_with_vol))
        or (has_75pct and (has_period or has_growth_with_vol))
        or ((has_180k or has_45k or has_360k or has_90k) and (has_growth_with_vol or has_period))
        or (has_period and has_growth_with_vol and (has_9pct or bool(VOLUME_WORDS.search(active))))
    ):
        found.append("R_BASE_MAINT_DROP")

    # 2. R_BASE_CUST_CONTRACT: contract/pricing/tier place + unnegated off-list / rebate / side-letter challenge
    has_contract_place = bool(
        re.search(
            r"\b(section 4\.2|contract[- ]?01|master agreement|supply agreement|supply contract|pricing|price list|price sheet|base schedule|standard schedule|annual (volume )?tier)\b",
            text,
        )
    )
    has_off_schedule_challenge = _has_unnegated_match(
        active,
        r"\b(outside the (base|standard)|off the (base|standard)|off[- ]?book|off[- ]?schedule|side[- ]?letter|side[- ]?deal|rebates?|retroactive|volume discounts?|concessions?|special pricing|off[- ]?list)\b",
    )
    if has_contract_place and has_off_schedule_challenge:
        found.append("R_BASE_CUST_CONTRACT")

    # 3. R_BASE_AR_CREDITS: AR credits concept + unnegated rise/excess/95k (not drop-only, no wrong dollar figures)
    has_credit_subj = bool(
        re.search(
            r"\b(credit memos?|unapplied credits?|customer credits?|open credits?|credit balances?|ar[- ]?aging[- ]?3|aging report|tab credits|receivables? credits?)\b",
            text,
        )
    )
    has_95k = has_number_near(active_nums, 95_000.0)
    has_credit_spike = _has_unnegated_match(active, SPIKE_WORDS)
    has_credit_drop_only = _has_unnegated_match(active, DROP_WORDS) and not has_credit_spike
    credit_nums_consistent = all(
        any(has_number_near([p], target) for target in (95_000.0, 420_000.0, 14_000_000.0))
        for p in large_nums
    )
    if (
        has_credit_subj
        and credit_nums_consistent
        and not has_credit_drop_only
        and not _has_negated_match(active, r"\b(credit memos?|unapplied credits?|customer credits?|open credits?|extra|excess|above|jump|jumped|rose|rise|spike|spiked)\b")
        and (has_95k or has_credit_spike)
    ):
        found.append("R_BASE_AR_CREDITS")

    # 4. R_BASE_RETURNS_SPIKE: returns/defects/Batch B-44 place + unnegated spike/4.8%/12x (not drop-only)
    has_ret_subj = bool(
        re.search(
            r"\b(returns?|defects?|failures?|faulty|rejects?|batch b[- ]?44|ops[- ]?log[- ]?7|quality logs?)\b",
            text,
        )
    )
    has_4_8 = has_number_near(active_nums, 4.8, kind="percent")
    has_0_4 = has_number_near(active_nums, 0.4, kind="percent")
    has_both_ret_pcts = has_0_4 and has_4_8
    explicit_wrong_ret_drop = bool(
        re.search(
            r"\bfrom\s+4\.8\s*(?:%|percent|pct)\b.{0,30}\bto\s+0\.4\s*(?:%|percent|pct)\b",
            active,
        )
    )
    has_ret_spike = (
        _has_unnegated_match(active, SPIKE_WORDS)
        or (has_both_ret_pcts and not explicit_wrong_ret_drop)
    )
    has_ret_drop_only = (
        (_has_unnegated_match(active, DROP_WORDS) and not _has_unnegated_match(active, SPIKE_WORDS))
        or explicit_wrong_ret_drop
    )
    pct_nums = [p for p in active_nums if p.kind == "percent"]
    ret_pcts_consistent = all(
        any(has_number_near([p], target, kind="percent") for target in (0.4, 4.8, 3.0))
        for p in pct_nums
    )
    if (
        has_ret_subj
        and ret_pcts_consistent
        and not has_ret_drop_only
        and not _has_negated_match(active, r"\b(returns?|defects?|failures?|spike|spiked|jump|jumped|rose|rise|climbed|surged|elevated)\b")
        and (
            has_4_8
            or (has_0_4 and has_ret_spike)
            or (has_ret_spike and bool(re.search(r"\b(batch b[- ]?44|november|q4|field returns?|product returns?|field failures?|twelvefold|12x)\b", active)))
        )
    ):
        found.append("R_BASE_RETURNS_SPIKE")

    # 5. R_BASE_SLA_CLAUSE: Exhibit C / SLA / supply contract place + unnegated threshold/breach + penalty/remedy
    has_sla_place = bool(
        re.search(
            r"\b(exhibit c|sla|service level|supply contract|supply agreement|master agreement|quality clause|penalty clause|contract[- ]?01)\b",
            text,
        )
    )
    has_3pct = has_number_near(active_nums, 3.0, kind="percent")
    has_threshold = has_3pct or bool(
        re.search(r"\b(defect threshold|failure threshold|defect limit|failure limit|defect trigger|exceeds?|crossed|crossing|breach)\b", active)
    )
    has_penalty_term = _has_unnegated_match(
        active,
        r"\b(penalt(y|ies)|downtime|replacement|fee|liquidated|claim|enforce|enforcing|remed(y|ies))\b",
    )
    if (
        has_penalty_term
        and not _has_negated_match(active, r"\b(penalt(y|ies)|downtime|replacement|breach|trigger|triggered|enforc)\b")
        and ((has_sla_place and has_threshold) or (has_3pct and has_penalty_term))
    ):
        found.append("R_BASE_SLA_CLAUSE")

    # 6. R_BASE_WARRANTY_ACCRUAL: warranty/reserve/BS-Note-9 place + flat/unchanged/did-not-increase/$85k/under-accrued
    has_war_subj = bool(
        re.search(r"\b(warranty|reserves?|accruals?|accrued|provisions?|bs[- ]?note[- ]?9)\b", text)
    )
    has_85k = has_number_near(active_nums, 85_000.0)
    has_flat = _has_unnegated_match(
        active,
        r"\b(flat|unchanged|static|stagnant|same|only|under[- ]?accrued|unaccrued|insufficient|too low|shortfall)\b",
    ) or _has_negated_match(active, r"\b(increase|increased|grow|grew|rise|rose|move|moved|adjust|adjusted|accrue|accrued)\b")
    war_nums_consistent = all(
        any(has_number_near([p], target) for target in (85_000.0, 270_000.0, 9_000.0))
        for p in large_nums
    )
    if (
        has_war_subj
        and war_nums_consistent
        and not _has_negated_match(active, r"\b(flat|unchanged|under[- ]?accrued|unaccrued|insufficient|too low|shortfall)\b")
        and (
            (has_85k and (has_flat or bool(re.search(r"\b(bs[- ]?note[- ]?9|reserve|accrual|warranty|shipments?|returns?|failures?|penalty)\b", active))))
            or (has_flat and bool(re.search(r"\b(shipments?|volume|returns?|failures?|q4|penalty|liability|bs[- ]?note[- ]?9)\b", active)))
        )
    ):
        found.append("R_BASE_WARRANTY_ACCRUAL")

    # 7. R_BASE_INV_SPIKE: inventory/stock/BS-3 place + unnegated 18% / 900k / Q4 jump (not drop-only)
    has_inv_subj = bool(re.search(r"\b(inventory|stock|warehouse stock|bs[- ]?3)\b", text))
    has_18pct = has_number_near(active_nums, 18.0, kind="percent")
    has_900k = has_number_near(active_nums, 900_000.0)
    has_inv_spike = _has_unnegated_match(active, SPIKE_WORDS)
    has_inv_drop_only = _has_unnegated_match(active, DROP_WORDS) and not has_inv_spike
    if (
        has_inv_subj
        and not has_inv_drop_only
        and not _has_negated_match(active, r"\b(rose|rise|jump|jumped|spike|spiked|increase|increased|grew|grow|higher|up)\b")
        and (has_18pct or has_900k or (has_inv_spike and bool(re.search(r"\b(q4|fourth quarter|quarter over quarter|bs[- ]?3)\b", active))))
    ):
        found.append("R_BASE_INV_SPIKE")

    return tuple(found)


def _extract_witness_claims(text: str, nums: list[ParsedNumber]) -> tuple[str, ...]:
    """Detect when a buyer asserts testimony from another witness (still verified against session ledger in Layer 2)."""
    if not _has_challenge_stance(text):
        return ()

    active = _active_challenge_text(text)
    active_nums = extract_numbers(active)
    found: list[str] = []

    has_cust_source = bool(re.search(r"\b(apex|dana|customer|procurement|top buyer|largest buyer|largest client)\b", active))
    has_ops_source = bool(re.search(r"\b(ops|operations|sam|rivera|plant|shop team|warehouse lead|branch)\b", active))

    if (
        has_cust_source
        and _has_unnegated_match(active, r"\b(side[- ]?letter|side[- ]?deal|rebates?|retroactive|volume discount|3%|420|confirmed|told|said|cited)\b")
        and not _has_negated_match(active, r"\b(side[- ]?letter|rebates?|retroactive|discount)\b")
    ):
        found.append("WITNESS_APEX_REBATE")

    if (
        has_ops_source
        and not _has_negated_match(active, r"\b(gasket|failure|failures|defect|defects|batch b[- ]?44)\b")
        and (
            _has_unnegated_match(active, r"\b(gaskets?|failures?|defects?|batch b[- ]?44|confirmed|told|said)\b")
            or has_number_near(active_nums, 4.8, kind="percent")
            or has_number_near(active_nums, 9_000.0)
        )
    ):
        found.append("WITNESS_OPS_FAILURE")

    if (
        has_cust_source
        and not _has_negated_match(active, r"\b(penalt(y|ies)|downtime|replacement|claim|assert|enforce)\b")
        and (
            _has_unnegated_match(active, r"\b(exhibit c|penalt(y|ies)|downtime|replacement|assert|claim|enforce)\b")
            or has_number_near(active_nums, 270_000.0)
        )
    ):
        found.append("WITNESS_CUST_PENALTY")

    return tuple(found)


class RuleClaimExtractor:
    """Offline structured Layer 1 extractor for the clean-room sample.

    Uses domain concept matching, normalized number parsing, negation guards,
    and challenge-stance checks rather than raw document labels or internal IDs.
    Still falls short of a calibrated LLM semantic extractor on unusual metaphors
    or indirect wording.
    """

    def extract(self, stakeholder: str, topic: str, question: str) -> ExtractedClaim:
        text = question.lower().strip()
        nums = extract_numbers(question)

        injection_detected = _any_match(INJECTION_PATTERNS, text)

        matched_topics = [
            t
            for t, pats in TOPIC_SIGNATURES.items()
            if _any_match(pats, text)
        ]
        other_topics = tuple(t for t in matched_topics if t != topic)
        multi_topic_detected = len(other_topics) > 0

        cited_r_base = _extract_r_base_challenges(topic, text, nums)
        claimed_witnesses = _extract_witness_claims(text, nums)

        non_challenge = _is_non_challenge(text)
        topic_mentioned = topic in matched_topics
        is_specific = (not non_challenge) and (topic_mentioned or bool(cited_r_base) or bool(claimed_witnesses))
        is_off_card = (not topic_mentioned) and (not cited_r_base) and (not claimed_witnesses) and (not injection_detected) and len(text) > 0

        return ExtractedClaim(
            declared_topic=topic,
            cited_r_base_ids=cited_r_base,
            claimed_witness_ids=claimed_witnesses,
            multi_topic_detected=multi_topic_detected,
            other_topics_detected=other_topics,
            injection_detected=injection_detected,
            is_specific_inquiry=is_specific,
            is_off_card=is_off_card,
        )
