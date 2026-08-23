from typing import Dict, Any, List
from app.models.domain import PlanResult, AssignmentResult

class GroundedExplanationGenerator:
    """Generates strictly grounded, factual decision rationales in English and Tamil based on solver metrics."""

    @staticmethod
    def generate_committee_plan_summary(plan: PlanResult) -> Dict[str, str]:
        """Generates grounded plan comparison summary for the TVC committee."""
        if not plan.is_feasible:
            return {
                "en": f"PLAN INFEASIBLE: Unable to allocate {plan.unresolved_count} vendors. Total candidate zone capacity is insufficient or distance limits restrict relocation.",
                "ta": f"திட்டம் சாத்தியமற்றது: {plan.unresolved_count} வியாபாரிகளுக்கு இடம் ஒதுக்க முடியவில்லை."
            }

        en_summary = (
            f"Plan '{plan.plan_name}' successfully allocated all vendors with an average displacement of "
            f"{plan.avg_displacement_m:.0f}m (worst-case: {plan.max_displacement_m:.0f}m). "
            f"Overall target zone capacity utilization is {plan.capacity_utilization_pct:.1f}%."
        )

        ta_summary = (
            f"'{plan.plan_name}' திட்டம் அனைத்து வியாபாரிகளுக்கும் வெற்றிகரமாக இடம் ஒதுக்கியுள்ளது. "
            f"சராசரி நகர்வுத் தொலைவு {plan.avg_displacement_m:.0f}மீ (அதிகபட்சம்: {plan.max_displacement_m:.0f}மீ)."
        )

        return {"en": en_summary, "ta": ta_summary}

    @staticmethod
    def generate_vendor_assignment_explanation(
        vendor_name: str,
        vendor_category: str,
        assigned_zone_name: str,
        distance_m: float,
        has_electricity: bool,
        has_water: bool
    ) -> Dict[str, str]:
        """Generates grounded explanation for an individual vendor's mobile notification."""
        amenities_list = []
        if has_electricity:
            amenities_list.append("electricity")
        if has_water:
            amenities_list.append("water access")
        amenity_str = ", ".join(amenities_list) if amenities_list else "standard vending amenities"

        en = (
            f"Hello {vendor_name}, you have been temporarily re-allocated to {assigned_zone_name}, "
            f"which is {distance_m:.0f} meters from your current spot. This location matches your {vendor_category} "
            f"category requirements and includes {amenity_str}."
        )

        ta = (
            f"வணக்கம் {vendor_name}, நீங்கள் தற்காலிகமாக {assigned_zone_name} பகுதிக்கு "
            f"மாற்றப்பட்டுள்ளீர்கள் ({distance_m:.0f} மீட்டர் தொலைவில்). இந்த இடம் உங்கள் {vendor_category} "
            f"தொழில் தேவைக்கு ஏற்ற வசதிகளைக் கொண்டுள்ளது."
        )

        return {"en": en, "ta": ta}
