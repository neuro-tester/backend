"""Текстовые инструкции для агентной цепочки, вынесенные из use case."""

from src.application.prompts.generation import (
    CHECKER_PREVENTION_INSTRUCTIONS,
    REGENERATION_REQUIREMENTS,
    build_regeneration_prompt,
    build_scenario_generation_prompt,
    type_instructions,
)
from src.application.prompts.profiles import (
    PROFILES,
    CoverageCase,
    TestTypeProfile,
    checker_brief,
    json_brief,
    planning_brief,
    profile_for,
    scenario_brief,
)

__all__ = [
    "CHECKER_PREVENTION_INSTRUCTIONS",
    "PROFILES",
    "REGENERATION_REQUIREMENTS",
    "CoverageCase",
    "TestTypeProfile",
    "build_regeneration_prompt",
    "build_scenario_generation_prompt",
    "checker_brief",
    "json_brief",
    "planning_brief",
    "profile_for",
    "scenario_brief",
    "type_instructions",
]
