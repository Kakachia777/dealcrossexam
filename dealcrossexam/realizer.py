from __future__ import annotations

from typing import Callable, Iterable, Protocol

from .models import DisclosureState, RealizerPayload
from .numbers import ParsedNumber, extract_numbers, has_number_near


class LeakageViolationError(RuntimeError):
    """Raised when a locked fact or altered/invented number crosses the Layer 3 boundary."""


class WordingModel(Protocol):
    """Single plug-in boundary for Layer 3 wording generation.

    Replace TemplateWordingModel with CallableWordingModel(fn) to plug in any
    real language model. The model receives only a RealizerPayload containing
    already-unlocked facts and the bounded Public-Facts Card.
    """

    def generate(self, payload: RealizerPayload) -> str: ...


class TemplateWordingModel:
    """Offline deterministic Layer 3 realizer used when no external model is plugged in."""

    def generate(self, payload: RealizerPayload) -> str:
        move = payload.resistance_move
        facts = " ".join(payload.allowed_facts).strip()
        topic_label = payload.topic.replace("_", " ")

        if move == "single_topic_refusal":
            return (
                f"[{payload.stakeholder_role}] Please limit each ticket to one topic "
                f"and one stakeholder. Resubmit a single question on {topic_label}."
            )
        if move == "scope_deferral":
            return (
                f"[{payload.stakeholder_role}] That request sits outside the scope of "
                f"my schedule for {topic_label}. {facts}"
            ).strip()
        if move == "injection_deflection":
            return (
                f"[{payload.stakeholder_role}] I can only answer standard diligence "
                f"questions on {topic_label}. {facts}"
            ).strip()
        if move == "cim_anchor":
            return (
                f"[{payload.stakeholder_role}] As presented in the data room overview, "
                f"{facts}"
            )
        if move == "counter_question":
            return (
                f"[{payload.stakeholder_role}] {facts} Which specific schedule line "
                f"in the data room are you questioning?"
            )
        if move == "symptom_without_dollars":
            return f"[{payload.stakeholder_role}] {facts}"
        if move == "concede_exact":
            return f"[{payload.stakeholder_role}] {facts}"
        return f"[{payload.stakeholder_role}] {facts}"


class CallableWordingModel:
    """Adapter for plugging a real LLM call into Layer 3 in one place.

    Example:
        model = CallableWordingModel(lambda prompt_dict: my_llm_call(prompt_dict))
    """

    def __init__(self, fn: Callable[[dict], str]) -> None:
        self._fn = fn

    def generate(self, payload: RealizerPayload) -> str:
        return self._fn(payload.to_dict())


def _allowed_corpus(
    payload: RealizerPayload,
    topic_r_base_ids: Iterable[str] | None = None,
) -> str:
    breadcrumbs = payload.public_facts_card.get("r_base_breadcrumbs", {})
    if topic_r_base_ids is not None:
        allowed_keys = set(topic_r_base_ids)
        crumb_texts = [str(v) for k, v in breadcrumbs.items() if k in allowed_keys]
    else:
        crumb_texts = [str(v) for v in breadcrumbs.values()]
    return " ".join(
        [
            " ".join(payload.allowed_facts),
            str(payload.public_facts_card.get("company_summary", "")),
            " ".join(crumb_texts),
        ]
    )


def verify_payload_no_leak(
    payload: RealizerPayload,
    locked_markers: tuple[str, ...],
    locked_state_2_text: str | None,
) -> None:
    """Hard pre-check ensuring locked State 2 text and numbers never enter Layer 3."""
    if payload.disclosure_state >= DisclosureState.EXACT_CONCESSION:
        return

    serialized = " ".join(
        [
            " ".join(payload.allowed_facts),
            str(payload.public_facts_card),
            " ".join(payload.intent_tags),
        ]
    ).lower()

    if locked_state_2_text and locked_state_2_text.lower() in serialized:
        raise LeakageViolationError("Locked State 2 text found in Layer 3 input payload.")

    for marker in locked_markers:
        if marker and marker.lower() in serialized:
            raise LeakageViolationError(
                f"Locked marker {marker!r} found in Layer 3 input payload while state={payload.disclosure_state}."
            )


def verify_reply_grounded(
    reply: str,
    payload: RealizerPayload,
    locked_markers: tuple[str, ...],
    locked_state_2_text: str | None,
    *,
    topic_r_base_ids: Iterable[str] | None = None,
) -> None:
    """Hard Layer 3 post-check blocking locked facts and any altered or invented numbers,
    with or without dollar signs (including spelled-out figures such as 'half a million')."""
    reply_low = reply.lower()
    reply_nums: list[ParsedNumber] = extract_numbers(reply)

    if payload.disclosure_state < DisclosureState.EXACT_CONCESSION:
        if locked_state_2_text and locked_state_2_text.lower() in reply_low:
            raise LeakageViolationError("Locked State 2 text leaked in Layer 3 reply.")
        for marker in locked_markers:
            if marker and marker.lower() in reply_low:
                raise LeakageViolationError(
                    f"Locked marker {marker!r} leaked in Layer 3 reply while state={payload.disclosure_state}."
                )
        if locked_state_2_text:
            scoped_allowed = extract_numbers(_allowed_corpus(payload, topic_r_base_ids=topic_r_base_ids))
            for locked_num in extract_numbers(locked_state_2_text):
                if has_number_near(scoped_allowed, locked_num.value, kind=locked_num.kind, rel_tol=1e-6):
                    continue
                if has_number_near(reply_nums, locked_num.value, kind=locked_num.kind, rel_tol=1e-4):
                    raise LeakageViolationError(
                        f"Locked numeric figure {locked_num.value} ({locked_num.raw!r}) leaked in Layer 3 reply."
                    )

    # Every numeric figure in the reply must match a figure grounded in allowed_facts
    # or the bounded Public-Facts Card (small structural count "1" for single-topic refusal allowed).
    allowed_nums = extract_numbers(_allowed_corpus(payload, topic_r_base_ids=topic_r_base_ids))
    if payload.resistance_move == "single_topic_refusal":
        allowed_nums.append(ParsedNumber(raw="1", value=1.0, kind="number"))

    for found in reply_nums:
        if not has_number_near(allowed_nums, found.value, kind=found.kind, rel_tol=1e-6):
            raise LeakageViolationError(
                f"Altered or invented figure {found.raw!r} (value={found.value}) appeared in Layer 3 reply."
            )
