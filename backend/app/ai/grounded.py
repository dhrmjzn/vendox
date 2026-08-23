"""Grounded explanation of an allocation decision.

The trust boundary in one file. The backend assembles an
:class:`ExplanationFacts` object from optimiser output, GIS distances and rule
evaluations. The language model receives *only* that object and is asked to
phrase it in English and Tamil. It has no database access and no tools, so it
cannot introduce a fact that the system did not establish.

Then the output is checked: every number the model wrote must appear in the
facts it was given. An explanation that invents a distance is discarded and the
deterministic template is used instead. That check is what makes "grounded"
a property of the system rather than a claim about the prompt.

If no API key is configured, or the provider is unreachable, the template path
runs and the workflow is unaffected.
"""

from __future__ import annotations

import logging
import re
from dataclasses import asdict, dataclass, field
from typing import Any

from app.config import settings

logger = logging.getLogger(__name__)

# Numbers written as digits, including decimals and thousands separators.
_NUMBER = re.compile(r"\d[\d,]*\.?\d*")

# Identifiers such as V-101 or Z-05 carry digits but assert no quantity, so they
# are removed before the scan. Without this the validator rejects its own
# correct output for quoting a vendor code.
_IDENTIFIER = re.compile(r"\b[A-Za-z]+-?\d+\b")


@dataclass
class RuleCheck:
    rule: str
    passed: bool
    detail: str


@dataclass
class ExplanationFacts:
    """Everything the model is allowed to know. Nothing else reaches the prompt."""

    vendor_code: str
    vendor_name: str
    vendor_category: str
    current_zone_name: str
    assigned_zone_code: str
    assigned_zone_name: str
    distance_m: int
    distance_limit_m: int
    zone_available_before: int
    zone_available_after: int
    preference_rank: int | None
    plan_name: str
    objective: str
    rule_checks: list[RuleCheck] = field(default_factory=list)
    rejected_alternatives: list[dict[str, Any]] = field(default_factory=list)

    def numeric_vocabulary(self) -> set[str]:
        """Every number the model may legitimately use."""
        allowed = {
            str(self.distance_m),
            str(self.distance_limit_m),
            str(self.zone_available_before),
            str(self.zone_available_after),
            f"{self.distance_m / 1000:.1f}",
            f"{self.distance_limit_m / 1000:.1f}",
        }
        if self.preference_rank is not None:
            allowed.add(str(self.preference_rank + 1))
        for alt in self.rejected_alternatives:
            for value in alt.values():
                if isinstance(value, (int, float)):
                    allowed.add(str(int(value)))
                    allowed.add(f"{value / 1000:.1f}")
        # Small integers appear naturally in prose ("all 3 checks").
        allowed.update(str(n) for n in range(0, len(self.rule_checks) + 1))
        return allowed


def ungrounded_numbers(text: str, facts: ExplanationFacts) -> list[str]:
    """Numbers in the text that the facts do not support."""
    allowed = facts.numeric_vocabulary()
    found = []
    scannable = _IDENTIFIER.sub(" ", text)
    for raw in _NUMBER.findall(scannable):
        token = raw.replace(",", "").rstrip(".")
        if not token:
            continue
        if token in allowed:
            continue
        # Tolerate a trailing zero difference, e.g. "1.0" vs "1".
        try:
            if f"{float(token):.0f}" in allowed or f"{float(token):.1f}" in allowed:
                continue
        except ValueError:
            pass
        found.append(token)
    return found


# --------------------------------------------------------------------------
# deterministic renderer - always available
# --------------------------------------------------------------------------


def render_template(facts: ExplanationFacts) -> dict[str, str]:
    passed = [c for c in facts.rule_checks if c.passed]

    en_parts = [
        f"{facts.vendor_name} ({facts.vendor_code}) is proposed for "
        f"{facts.assigned_zone_name} ({facts.assigned_zone_code}), "
        f"{facts.distance_m} m from their current pitch at {facts.current_zone_name}.",
        f"That is within the {facts.distance_limit_m} m limit set for this vendor.",
        f"The zone had {facts.zone_available_before} free pitches and will have "
        f"{facts.zone_available_after} after this allocation.",
    ]
    if facts.preference_rank is not None:
        en_parts.append(
            f"It is choice number {facts.preference_rank + 1} on this vendor's "
            f"list of preferred zones."
        )
    else:
        en_parts.append("It was not among the zones this vendor nominated.")
    en_parts.append(
        f"All {len(passed)} eligibility checks passed: "
        + "; ".join(c.detail for c in passed)
        + "."
    )
    if facts.rejected_alternatives:
        alt = facts.rejected_alternatives[0]
        en_parts.append(
            f"{alt.get('zone_code')} was not used because {alt.get('reason')}."
        )

    ta_parts = [
        f"{facts.vendor_name} ({facts.vendor_code}) அவர்களுக்கு "
        f"{facts.assigned_zone_name} ({facts.assigned_zone_code}) பரிந்துரைக்கப்படுகிறது. "
        f"தற்போதைய இடத்திலிருந்து {facts.distance_m} மீட்டர் தொலைவு.",
        f"இது அனுமதிக்கப்பட்ட {facts.distance_limit_m} மீட்டர் வரம்பிற்குள் உள்ளது.",
        f"அந்த பகுதியில் {facts.zone_available_before} இடங்கள் காலியாக இருந்தன; "
        f"இந்த ஒதுக்கீட்டிற்குப் பிறகு {facts.zone_available_after} இடங்கள் இருக்கும்.",
    ]
    if facts.preference_rank is not None:
        ta_parts.append(
            f"இது வியாபாரி விரும்பிய பட்டியலில் {facts.preference_rank + 1}-வது தேர்வாகும்."
        )
    ta_parts.append("அனைத்து தகுதி விதிகளும் சரிபார்க்கப்பட்டன.")

    return {"en": " ".join(en_parts), "ta": " ".join(ta_parts), "source": "template"}


# --------------------------------------------------------------------------
# model-written, then verified
# --------------------------------------------------------------------------


_SYSTEM = """You explain civic vending relocation decisions to the people affected.

You will be given a JSON object of facts established by the allocation system.
Write a short explanation in English and a short explanation in Tamil.

Absolute rules:
- Use ONLY the facts given. Never introduce a number, place, date or reason
  that is not in the JSON.
- Do not speculate about why a decision is fair, legal or beneficial.
- Do not mention being an AI, and do not mention the JSON.
- Plain language, suitable for someone with limited literacy. Short sentences.
- 3 to 5 sentences per language.

Reply with a JSON object only: {"en": "...", "ta": "..."}"""


def render_with_model(facts: ExplanationFacts) -> dict[str, str] | None:
    """Ask the model to phrase the facts. Returns None if unavailable or unusable."""
    if not settings.ANTHROPIC_API_KEY:
        return None

    try:
        import json

        import anthropic

        client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        message = client.messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=800,
            system=_SYSTEM,
            messages=[{"role": "user", "content": json.dumps(asdict(facts), default=str)}],
        )
        raw = "".join(block.text for block in message.content if block.type == "text")
        payload = json.loads(raw[raw.index("{") : raw.rindex("}") + 1])
        english, tamil = payload.get("en", ""), payload.get("ta", "")
        if not english or not tamil:
            return None

        # The verification step. Anything numeric the facts do not support
        # means the explanation is discarded, not repaired.
        invented = ungrounded_numbers(english, facts) + ungrounded_numbers(tamil, facts)
        if invented:
            logger.warning(
                "Discarding model explanation for %s: ungrounded numbers %s",
                facts.vendor_code,
                invented,
            )
            return None

        return {"en": english, "ta": tamil, "source": "model"}

    except Exception as exc:  # provider down, rate limited, malformed reply
        logger.warning("Explanation model unavailable (%s); using template", exc)
        return None


def explain(facts: ExplanationFacts) -> dict[str, str]:
    """Grounded explanation, model-written where possible and verified either way."""
    return render_with_model(facts) or render_template(facts)
