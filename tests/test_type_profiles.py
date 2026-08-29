import pytest

from src.application.prompts.profiles import (
    checker_brief,
    json_brief,
    planning_brief,
    scenario_brief,
)
from src.domain.entities.tests import TestType as TType
from src.domain.services.test_type_profiles import PROFILES, profile_for


class TestProfileShape:
    def test_every_test_type_has_a_profile(self) -> None:
        assert set(PROFILES) == {TType.UNIT, TType.INTEGRATION, TType.E2E}

    def test_unit_is_a_single_step(self) -> None:
        profile = profile_for(TType.UNIT)

        assert profile.min_steps == 1
        assert profile.max_steps == 1

    def test_integration_is_a_short_chain(self) -> None:
        profile = profile_for(TType.INTEGRATION)

        assert profile.min_steps == 2
        assert profile.max_steps == 5

    def test_e2e_is_the_longest(self) -> None:
        profile = profile_for(TType.E2E)

        assert profile.min_steps == 4
        assert profile.max_steps == 9

    def test_step_ranges_do_not_overlap_between_unit_and_integration(self) -> None:
        unit = profile_for(TType.UNIT)
        integration = profile_for(TType.INTEGRATION)

        assert unit.max_steps < integration.min_steps

    def test_unknown_type_falls_back_to_e2e(self) -> None:
        assert profile_for(None).test_type is TType.E2E

    @pytest.mark.parametrize("test_type", list(TType))
    def test_every_profile_requires_a_positive_case(self, test_type: TType) -> None:
        required = {case.key for case in profile_for(test_type).required_cases()}

        assert "positive" in required

    @pytest.mark.parametrize("test_type", list(TType))
    def test_every_profile_requires_an_auth_case(self, test_type: TType) -> None:
        required = {case.key for case in profile_for(test_type).required_cases()}

        assert "unauthorized" in required

    @pytest.mark.parametrize("test_type", list(TType))
    def test_scenario_targets_are_sane(self, test_type: TType) -> None:
        profile = profile_for(test_type)

        assert 0 < profile.min_scenarios <= profile.max_scenarios


class TestBriefs:
    @pytest.mark.parametrize("test_type", list(TType))
    def test_planning_brief_names_the_type_and_length(self, test_type: TType) -> None:
        profile = profile_for(test_type)
        brief = planning_brief(test_type)

        assert profile.title.upper() in brief
        assert profile.step_range in brief

    @pytest.mark.parametrize("test_type", list(TType))
    def test_planning_brief_carries_the_coverage_matrix(self, test_type: TType) -> None:
        brief = planning_brief(test_type)

        for case in profile_for(test_type).required_cases():
            assert case.title in brief

    def test_unit_planning_brief_forbids_crud_chains(self) -> None:
        brief = planning_brief(TType.UNIT)

        assert "Не строй цепочки" in brief

    def test_scenario_brief_overrides_system_message_length_rules(self) -> None:
        brief = scenario_brief(TType.UNIT)

        assert "ровно 1" in brief
        assert "приоритетнее" in brief

    def test_json_brief_forbids_reshaping(self) -> None:
        brief = json_brief(TType.INTEGRATION)

        assert "Не объединяй и не разбивай сценарии" in brief

    def test_checker_brief_names_issue_types(self) -> None:
        brief = checker_brief(TType.E2E)

        assert "coverage_gap" in brief
        assert "logic_error" in brief

    def test_briefs_differ_between_types(self) -> None:
        briefs = {planning_brief(test_type) for test_type in TType}

        assert len(briefs) == len(TType)
