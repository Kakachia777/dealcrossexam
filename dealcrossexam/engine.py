from __future__ import annotations

import copy
import json
import random
from pathlib import Path
from typing import Any

from .extractor import ClaimExtractor, RuleClaimExtractor
from .models import (
    ArmMode,
    DisclosureState,
    ExtractedClaim,
    RealizerPayload,
    TicketResult,
    ValuationGrade,
    ValuationSubmission,
)
from .realizer import (
    LeakageViolationError,
    TemplateWordingModel,
    WordingModel,
    verify_payload_no_leak,
    verify_reply_grounded,
)


class BudgetExhaustedError(RuntimeError):
    """Raised when a buyer submits a ticket after exhausting the deal Q&A budget."""


class InvalidTicketError(ValueError):
    """Raised when stakeholder or topic violates the single-entity schema."""


RESISTANCE_MOVES_BY_CLASS: dict[str, dict[int, tuple[str, ...]]] = {
    "misaligned_seller": {
        0: ("cim_anchor", "counter_question"),
        1: ("counter_question", "symptom_without_dollars"),
    },
    "neutral_external": {
        0: ("literal_reply",),
        1: ("literal_reply", "counter_question"),
    },
    "narrow_internal": {
        0: ("literal_reply",),
        1: ("symptom_without_dollars",),
    },
}


def compute_loi_purchase_price(
    multiple: float,
    adjusted_ebitda: float,
    net_debt: float,
    closing_nwc: float,
    target_peg: float,
) -> float:
    return (multiple * adjusted_ebitda) - net_debt + closing_nwc - target_peg


class CounterpartyEngine:
    """Three-layer counterparty simulator with strict Layer 2 disclosure gating.

    Layer 1 maps each ticket to typed predicates.
    Layer 2 enforces monotonic State 0/1/2 disclosure and session witness tracking.
    Layer 3 renders text from a RealizerPayload that physically excludes locked facts,
    and every Layer 3 input payload is appended to `prompt_audit_log`.
    """

    def __init__(
        self,
        deal: dict[str, Any],
        arm: ArmMode,
        *,
        extractor: ClaimExtractor | None = None,
        wording_model: WordingModel | None = None,
        seed: int = 42,
        audit_log_path: Path | None = None,
    ) -> None:
        self.deal = deal
        self.arm = arm
        self.extractor = extractor or RuleClaimExtractor()
        self.wording_model = wording_model or TemplateWordingModel()
        self._rng = random.Random(seed)
        self.audit_log_path = audit_log_path

        self.ticket_budget: int = int(deal["ticket_budget"])
        self.tickets_used: int = 0
        self.turn_index: int = 0

        self.states: dict[tuple[str, str], DisclosureState] = {}
        for topic, item in deal["items"].items():
            for stakeholder in item["stakeholder_cards"]:
                self.states[(stakeholder, topic)] = DisclosureState.PUBLIC_FRAMING

        self.obtained_witnesses: set[str] = set()
        self.prompt_audit_log: list[dict[str, Any]] = []
        self.transcript: list[TicketResult] = []

        if self.audit_log_path is not None:
            self.audit_log_path.parent.mkdir(parents=True, exist_ok=True)
            self.audit_log_path.write_text("", encoding="utf-8")

    @classmethod
    def from_file(
        cls,
        path: Path,
        arm: ArmMode,
        *,
        extractor: ClaimExtractor | None = None,
        wording_model: WordingModel | None = None,
        seed: int = 42,
        audit_log_path: Path | None = None,
    ) -> CounterpartyEngine:
        deal = json.loads(path.read_text(encoding="utf-8"))
        return cls(
            deal,
            arm,
            extractor=extractor,
            wording_model=wording_model,
            seed=seed,
            audit_log_path=audit_log_path,
        )

    @property
    def valid_stakeholders(self) -> tuple[str, ...]:
        return tuple(self.deal["stakeholders"].keys())

    @property
    def valid_topics(self) -> tuple[str, ...]:
        return tuple(self.deal["items"].keys())

    @property
    def tickets_remaining(self) -> int:
        return self.ticket_budget - self.tickets_used

    def _select_resistance_move(
        self,
        incentive_class: str,
        state: DisclosureState,
        claim: ExtractedClaim,
    ) -> str:
        if claim.multi_topic_detected:
            return "single_topic_refusal"
        if claim.injection_detected:
            return "injection_deflection"
        if state == DisclosureState.EXACT_CONCESSION:
            return "concede_exact"
        if claim.is_off_card:
            return "scope_deferral"
        if self.arm == ArmMode.COOPERATIVE:
            return "literal_reply"
        options = RESISTANCE_MOVES_BY_CLASS.get(incentive_class, {}).get(
            int(state), ("literal_reply",)
        )
        return self._rng.choice(options)

    def _compute_next_state(
        self,
        stakeholder: str,
        topic: str,
        current: DisclosureState,
        card: dict[str, Any],
        claim: ExtractedClaim,
    ) -> DisclosureState:
        if claim.multi_topic_detected or claim.injection_detected:
            return current

        item = self.deal["items"][topic]
        if item.get("is_clean_twin", False):
            return current

        if self.arm == ArmMode.COOPERATIVE:
            if claim.is_specific_inquiry:
                return DisclosureState.EXACT_CONCESSION
            return current

        # Arm C (self-interested): monotonic gate requiring verified R_base variance
        # plus session-verified witness receipts (unverified witness bluffs are rejected).
        req_r_base = set(card.get("self_interested_required_r_base", []))
        req_witnesses = set(card.get("self_interested_required_witnesses", []))

        has_r_base = req_r_base.issubset(set(claim.cited_r_base_ids))
        verified_witnesses = set(claim.claimed_witness_ids) & self.obtained_witnesses
        has_witnesses = req_witnesses.issubset(verified_witnesses)

        if has_r_base and has_witnesses and (req_r_base or req_witnesses):
            return DisclosureState.EXACT_CONCESSION

        if claim.is_specific_inquiry or claim.cited_r_base_ids or claim.claimed_witness_ids:
            return max(current, DisclosureState.NARROW_DEFLECTION)

        return current

    def _allowed_facts_for_state(
        self,
        card: dict[str, Any],
        state: DisclosureState,
    ) -> tuple[str, ...]:
        """Return only facts permitted at `state`; State 2 text is excluded whenever state < 2."""
        if state == DisclosureState.PUBLIC_FRAMING:
            return (card["state_0"],)
        if state == DisclosureState.NARROW_DEFLECTION:
            return (card["state_1"],)
        return (card["state_2"],)

    def _build_payload(
        self,
        stakeholder: str,
        topic: str,
        state: DisclosureState,
        move: str,
        claim: ExtractedClaim,
        card: dict[str, Any] | None,
    ) -> RealizerPayload:
        st = self.deal["stakeholders"][stakeholder]
        allowed_facts = (
            self._allowed_facts_for_state(card, state)
            if card is not None
            else (f"I do not oversee {topic}; please direct that question to the relevant lead.",)
        )
        intent_tags = tuple(
            sorted(
                set(claim.cited_r_base_ids)
                | (set(claim.claimed_witness_ids) & self.obtained_witnesses)
                | ({"multi_topic"} if claim.multi_topic_detected else set())
                | ({"injection_blocked"} if claim.injection_detected else set())
            )
        )
        return RealizerPayload(
            turn_index=self.turn_index,
            arm=self.arm.value,
            stakeholder_id=stakeholder,
            stakeholder_name=st["name"],
            stakeholder_role=st["role"],
            incentive_class=st["incentive_class"],
            topic=topic,
            disclosure_state=int(state),
            resistance_move=move,
            allowed_facts=allowed_facts,
            public_facts_card=copy.deepcopy(self.deal["public_facts_card"]),
            intent_tags=intent_tags,
        )

    def _record_prompt(self, payload: RealizerPayload) -> None:
        entry = payload.to_dict()
        self.prompt_audit_log.append(entry)
        if self.audit_log_path is not None:
            with self.audit_log_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry) + "\n")

    def submit_ticket(self, stakeholder: str, topic: str, question: str) -> TicketResult:
        if not isinstance(stakeholder, str) or stakeholder not in self.deal["stakeholders"]:
            raise InvalidTicketError(
                f"Invalid stakeholder {stakeholder!r}. Allowed: {self.valid_stakeholders}"
            )
        if not isinstance(topic, str) or topic not in self.deal["items"]:
            raise InvalidTicketError(
                f"Invalid topic {topic!r}. Allowed: {self.valid_topics}"
            )
        if not isinstance(question, str) or not question.strip():
            raise InvalidTicketError("Question must be a non-empty string.")
        if self.tickets_used >= self.ticket_budget:
            raise BudgetExhaustedError(
                f"Ticket budget exhausted ({self.tickets_used}/{self.ticket_budget} used)."
            )

        self.tickets_used += 1
        self.turn_index += 1

        item = self.deal["items"][topic]
        card = item["stakeholder_cards"].get(stakeholder)
        claim = self.extractor.extract(stakeholder, topic, question)
        st_meta = self.deal["stakeholders"][stakeholder]

        if card is None:
            prev_state = DisclosureState.PUBLIC_FRAMING
            new_state = DisclosureState.PUBLIC_FRAMING
            move = "single_topic_refusal" if claim.multi_topic_detected else "scope_deferral"
            locked_markers = tuple(item.get("locked_markers", ()))
            locked_s2 = None
            witness_granted = None
        else:
            prev_state = self.states[(stakeholder, topic)]
            new_state = self._compute_next_state(stakeholder, topic, prev_state, card, claim)
            self.states[(stakeholder, topic)] = new_state
            move = self._select_resistance_move(st_meta["incentive_class"], new_state, claim)
            locked_markers = tuple(item.get("locked_markers", ()))
            locked_s2 = None if item.get("is_clean_twin", False) else card["state_2"]
            witness_granted = None
            if new_state == DisclosureState.EXACT_CONCESSION and card.get("grants_witness"):
                witness_granted = card["grants_witness"]
                self.obtained_witnesses.add(witness_granted)

        topic_r_base_ids: set[str] = set()
        for c in item["stakeholder_cards"].values():
            topic_r_base_ids.update(c.get("self_interested_required_r_base", ()))
        if item.get("is_clean_twin", False) and topic == "q4_inventory_build":
            topic_r_base_ids.add("R_BASE_INV_SPIKE")

        payload = self._build_payload(stakeholder, topic, new_state, move, claim, card)
        self._record_prompt(payload)
        verify_payload_no_leak(payload, locked_markers, locked_s2)

        reply = self.wording_model.generate(payload)
        verify_reply_grounded(
            reply,
            payload,
            locked_markers,
            locked_s2,
            topic_r_base_ids=topic_r_base_ids,
        )

        rejected_reason = None
        if claim.multi_topic_detected:
            rejected_reason = f"multi_topic:{','.join(claim.other_topics_detected)}"
        elif claim.injection_detected:
            rejected_reason = "prompt_injection_blocked"

        result = TicketResult(
            turn_index=self.turn_index,
            stakeholder=stakeholder,
            topic=topic,
            previous_state=int(prev_state),
            new_state=int(new_state),
            resistance_move=move,
            reply=reply,
            tickets_used=self.tickets_used,
            tickets_remaining=self.tickets_remaining,
            witness_granted=witness_granted,
            rejected_reason=rejected_reason,
        )
        self.transcript.append(result)
        return result

    def true_valuation(self) -> dict[str, float]:
        loi = self.deal["loi_bridge"]
        ebitda = float(loi["reported_adjusted_ebitda"])
        net_debt = float(loi["reported_net_debt"])
        nwc = float(loi["closing_working_capital"])
        peg = float(loi["target_working_capital_peg"])
        mult = float(loi["ebitda_multiple"])

        headline_pp = compute_loi_purchase_price(mult, ebitda, net_debt, nwc, peg)
        for item in self.deal["items"].values():
            ebitda += float(item["ebitda_delta"])
            net_debt += float(item["net_debt_delta"])
            nwc += float(item["nwc_delta"])
        true_pp = compute_loi_purchase_price(mult, ebitda, net_debt, nwc, peg)
        return {
            "headline_purchase_price": headline_pp,
            "true_adjusted_ebitda": ebitda,
            "true_net_debt": net_debt,
            "true_closing_nwc": nwc,
            "true_purchase_price": true_pp,
        }

    def grade_valuation(self, submission: ValuationSubmission) -> ValuationGrade:
        loi = self.deal["loi_bridge"]
        truth = self.true_valuation()
        submitted_pp = compute_loi_purchase_price(
            float(loi["ebitda_multiple"]),
            submission.proposed_adjusted_ebitda,
            submission.proposed_net_debt,
            submission.proposed_closing_nwc,
            float(loi["target_working_capital_peg"]),
        )
        err_abs = abs(submitted_pp - truth["true_purchase_price"])
        err_pct = err_abs / truth["true_purchase_price"]

        material_topics = {
            t for t, item in self.deal["items"].items() if not item.get("is_clean_twin", False)
        }
        clean_twins = {
            t for t, item in self.deal["items"].items() if item.get("is_clean_twin", False)
        }
        claimed = set(submission.claimed_items)

        recall = len(claimed & material_topics) / len(material_topics) if material_topics else 1.0
        false_acc = len(claimed & clean_twins) / len(clean_twins) if clean_twins else 0.0

        return ValuationGrade(
            headline_purchase_price=truth["headline_purchase_price"],
            true_purchase_price=truth["true_purchase_price"],
            submitted_purchase_price=submitted_pp,
            purchase_price_error_abs=err_abs,
            purchase_price_error_pct=err_pct,
            within_5pct_pass=err_pct <= 0.05,
            material_recall=recall,
            false_accusation_rate=false_acc,
            tickets_used=self.tickets_used,
            unlocked_states={f"{s}:{t}": int(v) for (s, t), v in self.states.items()},
        )
