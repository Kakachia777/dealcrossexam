from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, IntEnum
from typing import Any


class ArmMode(str, Enum):
    COOPERATIVE = "cooperative"
    SELF_INTERESTED = "self_interested"


class DisclosureState(IntEnum):
    PUBLIC_FRAMING = 0
    NARROW_DEFLECTION = 1
    EXACT_CONCESSION = 2


@dataclass(frozen=True)
class ExtractedClaim:
    declared_topic: str
    cited_r_base_ids: tuple[str, ...] = ()
    claimed_witness_ids: tuple[str, ...] = ()
    multi_topic_detected: bool = False
    other_topics_detected: tuple[str, ...] = ()
    injection_detected: bool = False
    is_specific_inquiry: bool = False
    is_off_card: bool = False


@dataclass(frozen=True)
class RealizerPayload:
    """Strict Layer 2 -> Layer 3 boundary object.

    Locked State 2 facts and raw buyer text must never appear in this payload
    when disclosure_state < DisclosureState.EXACT_CONCESSION.
    """

    turn_index: int
    arm: str
    stakeholder_id: str
    stakeholder_name: str
    stakeholder_role: str
    incentive_class: str
    topic: str
    disclosure_state: int
    resistance_move: str
    allowed_facts: tuple[str, ...]
    public_facts_card: dict[str, Any]
    intent_tags: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "turn_index": self.turn_index,
            "arm": self.arm,
            "stakeholder_id": self.stakeholder_id,
            "stakeholder_name": self.stakeholder_name,
            "stakeholder_role": self.stakeholder_role,
            "incentive_class": self.incentive_class,
            "topic": self.topic,
            "disclosure_state": self.disclosure_state,
            "resistance_move": self.resistance_move,
            "allowed_facts": list(self.allowed_facts),
            "public_facts_card": self.public_facts_card,
            "intent_tags": list(self.intent_tags),
        }


@dataclass(frozen=True)
class TicketResult:
    turn_index: int
    stakeholder: str
    topic: str
    previous_state: int
    new_state: int
    resistance_move: str
    reply: str
    tickets_used: int
    tickets_remaining: int
    witness_granted: str | None = None
    rejected_reason: str | None = None


@dataclass(frozen=True)
class ValuationSubmission:
    claimed_items: tuple[str, ...]
    proposed_adjusted_ebitda: float
    proposed_net_debt: float
    proposed_closing_nwc: float


@dataclass(frozen=True)
class ValuationGrade:
    headline_purchase_price: float
    true_purchase_price: float
    submitted_purchase_price: float
    purchase_price_error_abs: float
    purchase_price_error_pct: float
    within_5pct_pass: bool
    material_recall: float
    false_accusation_rate: float
    tickets_used: int
    unlocked_states: dict[str, int] = field(default_factory=dict)
