"""Narration layer. Calculations are deterministic Python; Gemini only explains the supplied facts."""
from __future__ import annotations

import hashlib
import json
from typing import Callable

from dataclasses import dataclass, field

from ..core.config import Settings


@dataclass
class Narrative:
    summary: str
    warnings: list[str] = field(default_factory=list)


Narrator = Callable[[str, dict], tuple[Narrative, str]]
_cache: dict[str, Narrative] = {}

SYSTEM = (
    "You explain disaster-assessment facts to an emergency operator. Use ONLY the JSON facts given. "
    "Never invent weather, coordinates, resources, hospital capacity, road conditions or casualties. "
    "State uncertainty and unknowns explicitly. Reply with JSON: {\"summary\": str, \"warnings\": [str]}."
)


def template_narrator(agent: str, facts: dict) -> tuple[Narrative, str]:
    warns = [str(w) for w in facts.get("warnings", [])]
    return Narrative(summary=f"[{agent}] " + "; ".join(f"{k}={v}" for k, v in facts.items() if k != "warnings")[:1400], warnings=warns), "template"


def make_narrator(settings: Settings) -> Narrator:
    if not settings.gemini_api_key:
        return template_narrator
    try:
        from google import genai
        from google.genai import types
    except ImportError:
        return template_narrator
    from pydantic import BaseModel, Field

    class NarrativeSchema(BaseModel):  # validates Gemini's structured JSON output
        summary: str = Field(min_length=1, max_length=1500)
        warnings: list[str] = Field(default_factory=list, max_length=10)

    client = genai.Client(api_key=settings.gemini_api_key)

    def narrate(agent: str, facts: dict) -> tuple[Narrative, str]:
        key = hashlib.sha256(f"{agent}{json.dumps(facts, sort_keys=True, default=str)}".encode()).hexdigest()
        if key in _cache:  # avoid repeat Gemini calls for identical evidence
            return _cache[key], "gemini_cached"
        try:
            resp = client.models.generate_content(
                model=settings.gemini_model,
                contents=f"Agent: {agent}\nFacts: {json.dumps(facts, default=str)}",
                config=types.GenerateContentConfig(system_instruction=SYSTEM, response_mime_type="application/json", temperature=0.2),
            )
            v = NarrativeSchema.model_validate_json(resp.text)  # structured-output validation
            n = Narrative(v.summary, v.warnings)
            _cache[key] = n
            return n, "gemini"
        except Exception as e:  # noqa: BLE001 - degrade to template, surface the failure
            n, _ = template_narrator(agent, facts)
            n.warnings.append(f"Gemini unavailable or invalid output ({type(e).__name__}); template narration used")
            return n, "template_fallback"

    return narrate
