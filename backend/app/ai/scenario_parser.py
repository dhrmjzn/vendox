import json
import re
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
import httpx
from app.config import settings
from app.models.domain import ScenarioExtractedConstraints

class ParsedScenarioOutput(BaseModel):
    title: str = Field(description="Short descriptive title of the disruption event")
    affected_zone_codes: List[str] = Field(description="List of zone codes affected, e.g. ['Z-01', 'Z-02']")
    closure_duration_days: int = Field(default=14, description="Duration of closure in days")
    closure_reason: str = Field(description="Reason for closure, e.g. Road Work, Flooding")
    special_rules: List[str] = Field(default_factory=list, description="Any specific restrictions or priority vendor categories")

class AIScenarioParser:
    """Parses natural language civic disruption descriptions into validated structured Pydantic objects."""

    def __init__(self, available_zone_codes: List[str]):
        self.available_zone_codes = available_zone_codes

    async def parse_scenario_description(self, raw_text: str) -> ParsedScenarioOutput:
        """Parses natural language input using Anthropic API or heuristic rule fallback."""
        if settings.ANTHROPIC_API_KEY:
            try:
                return await self._parse_with_llm(raw_text)
            except Exception as e:
                # Log error and fallback to heuristic rule parser
                print(f"[AIScenarioParser] LLM parsing failed: {e}. Falling back to rule parser.")

        return self._parse_with_heuristics(raw_text)

    async def _parse_with_llm(self, raw_text: str) -> ParsedScenarioOutput:
        prompt = f"""
You are a civic scenario parser for street vending relocation planning.
Extract structured scenario information from the following natural language disruption description.

Available Zone Codes in Database: {self.available_zone_codes}

Rules:
1. affected_zone_codes MUST only contain codes from the available list: {self.available_zone_codes}.
2. Output ONLY valid JSON matching this structure:
{{
  "title": "Short title",
  "affected_zone_codes": ["Z-01"],
  "closure_duration_days": 14,
  "closure_reason": "Road Construction",
  "special_rules": ["Prioritize fruit vendors"]
}}

Description Text:
"{raw_text}"
"""
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": settings.ANTHROPIC_API_KEY,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json"
                },
                json={
                    "model": settings.ANTHROPIC_MODEL,
                    "max_tokens": 500,
                    "messages": [{"role": "user", "content": prompt}]
                }
            )
            resp.raise_for_status()
            data = resp.json()
            content_text = data["content"][0]["text"].strip()
            
            # Extract JSON block if wrapped in markdown ```json
            match = re.search(r"\{.*\}", content_text, re.DOTALL)
            if match:
                json_str = match.group(0)
                parsed_dict = json.loads(json_str)
                return ParsedScenarioOutput(**parsed_dict)
            
            raise ValueError(f"Could not extract JSON from LLM response: {content_text}")

    def _parse_with_heuristics(self, raw_text: str) -> ParsedScenarioOutput:
        """Deterministic regex/keyword fallback parser."""
        found_zones = []
        raw_upper = raw_text.upper()

        # Extract zone codes mentioned in text
        for code in self.available_zone_codes:
            if code in raw_upper or code.replace("-", " ") in raw_upper or f"ZONE {code[-1]}" in raw_upper or f"ZONE {code[-2:]}" in raw_upper:
                found_zones.append(code)

        if not found_zones and self.available_zone_codes:
            # Default to first zone if none explicitly matched
            found_zones = [self.available_zone_codes[0]]

        # Extract duration
        duration_match = re.search(r"(\d+)\s*(day|days|week|weeks|month|months)", raw_text, re.IGNORECASE)
        days = 14
        if duration_match:
            val = int(duration_match.group(1))
            unit = duration_match.group(2).lower()
            if "week" in unit:
                days = val * 7
            elif "month" in unit:
                days = val * 30
            else:
                days = val

        # Reason extraction
        reason = "Civic Infrastructure Work"
        if "flood" in raw_text.lower():
            reason = "Flooding Emergency"
        elif "metro" in raw_text.lower() or "rail" in raw_text.lower():
            reason = "Metro Rail Infrastructure Work"
        elif "festival" in raw_text.lower() or "event" in raw_text.lower():
            reason = "Public Event / Festival Zone"

        return ParsedScenarioOutput(
            title=f"Relocation Scenario - {found_zones[0] if found_zones else 'City Zone'}",
            affected_zone_codes=found_zones,
            closure_duration_days=days,
            closure_reason=reason,
            special_rules=["Standard category capacity and distance threshold constraints applied"]
        )
