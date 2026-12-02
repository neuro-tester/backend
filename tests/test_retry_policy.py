from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from src.application.dto.generation import DEFAULT_RETRY_POLICY, GenerateTestCommand, RetryPolicy
from src.application.use_cases.generate_test_base import BaseGenerateTestUseCase
from src.application.use_cases.generation_pipeline import GenerationPlan
from src.config import Config
from src.domain.entities.tests import TestType as TType
from src.domain.services.checker_policy import blocking_issues


def _coverage_result() -> dict:
    return {
        "status": "issues_found",
        "summary": "Покрыт только happy path",
        "issues": [
            {
                "type": "coverage_gap",
                "scenario_index": 0,
                "step_index": None,
                "description": "Нет негативных сценариев",
            }
        ],
    }


def _contract_result() -> dict:
    return {
        "status": "issues_found",
        "summary": "Endpoint отсутствует в спецификации",
        "issues": [
            {
                "type": "endpoint_not_in_spec",
                "severity": "blocking",
                "scenario_index": 0,
                "step_index": 0,
                "description": "Endpoint GET /nope отсутствует в спецификации",
            }
        ],
    }


class TestEffectiveAttempts:
    def test_disabled_policy_yields_no_attempts(self) -> None:
        assert RetryPolicy(enabled=False, max_attempts=5).effective_attempts == 0

    def test_enabled_policy_uses_configured_attempts(self) -> None:
        assert RetryPolicy(enabled=True, max_attempts=5).effective_attempts == 5

    def test_zero_attempts_disables_loop_even_when_enabled(self) -> None:
        assert RetryPolicy(enabled=True, max_attempts=0).effective_attempts == 0

    def test_defaults_match_previous_hardcoded_behaviour(self) -> None:
        assert DEFAULT_RETRY_POLICY.enabled is True
        assert DEFAULT_RETRY_POLICY.effective_attempts == 2


class TestFromConfig:
    def test_policy_is_built_from_config(self) -> None:
        config = Config(
            _env_file=None,
            GENERATION_RETRY_ENABLED=False,
            GENERATION_MAX_RETRY_ATTEMPTS=3,
            GENERATION_RETRY_ON_COVERAGE_GAP=True,
            GENERATION_RETRY_ON_EMPTY=False,
        )

        policy = RetryPolicy.from_config(config)

        assert policy == RetryPolicy(
            enabled=False,
            max_attempts=3,
            retry_on_coverage_gap=True,
            retry_on_empty=False,
        )

    def test_config_defaults_keep_coverage_non_blocking(self) -> None:
        policy = RetryPolicy.from_config(Config(_env_file=None))

        assert policy.retry_on_coverage_gap is False
        assert policy.retry_on_empty is True
        assert policy.effective_attempts == 2


class TestCoverageGapBlocking:
    def test_coverage_gap_is_soft_by_default(self) -> None:
        assert blocking_issues(_coverage_result()) == []

    def test_coverage_gap_blocks_when_policy_enabled(self) -> None:
        issues = blocking_issues(_coverage_result(), coverage_is_blocking=True)

        assert len(issues) == 1
        assert issues[0]["type"] == "coverage_gap"

    def test_contract_issue_blocks_regardless_of_policy(self) -> None:
        assert len(blocking_issues(_contract_result())) == 1
        assert len(blocking_issues(_contract_result(), coverage_is_blocking=True)) == 1

    def test_explicit_soft_severity_wins_over_coverage_policy(self) -> None:
        result = _coverage_result()
        result["issues"][0]["severity"] = "soft"

        assert blocking_issues(result, coverage_is_blocking=True) == []

    def test_missing_step_stays_soft_under_coverage_policy(self) -> None:
        result = {
            "status": "issues_found",
            "summary": "Пропущен шаг",
            "issues": [{"type": "missing_step", "description": "Пропущен шаг проверки"}],
        }

        assert blocking_issues(result, coverage_is_blocking=True) == []


class TestLlmRetryConfig:
    def test_llm_retries_are_zero_when_disabled(self) -> None:
        config = Config(_env_file=None, LLM_RETRY_ENABLED=False, LLM_MAX_RETRIES=3)

        assert (config.LLM_MAX_RETRIES if config.LLM_RETRY_ENABLED else 0) == 0

    def test_llm_retry_defaults_match_previous_hardcoded_value(self) -> None:
        config = Config(_env_file=None)

        assert config.LLM_RETRY_ENABLED is True
        assert config.LLM_MAX_RETRIES == 2


class TestFanoutConfig:
    def test_fanout_is_enabled_by_default(self) -> None:
        assert Config(_env_file=None).GENERATION_FANOUT_ENABLED is True

    def test_concurrency_default(self) -> None:
        assert Config(_env_file=None).GENERATION_SCENARIO_CONCURRENCY == 4


def _e2e_scenario(name: str) -> dict:
    return {
        "scenario_name": name,
        "steps": [
            {"method": "GET", "path": f"/{name}/{index}", "request": {}}
            for index in range(4)
        ],
    }


def _blocking_result(*scenario_indexes: int) -> dict:
    return {
        "status": "issues_found",
        "summary": "Есть ошибки контракта",
        "issues": [
            {
                "type": "endpoint_not_in_spec",
                "severity": "blocking",
                "scenario_index": index,
                "step_index": 0,
                "description": "Endpoint отсутствует в спецификации",
            }
            for index in scenario_indexes
        ],
    }


@pytest.mark.asyncio
async def test_worsening_retry_stops_and_saves_valid_part_of_best_attempt() -> None:
    first = {"scenarios": [_e2e_scenario("bad"), _e2e_scenario("valid")]}
    worse = {"scenarios": [_e2e_scenario("bad-one"), _e2e_scenario("bad-two")]}
    pipeline = SimpleNamespace(
        build_spec_context=AsyncMock(return_value=SimpleNamespace(index=None)),
        plan=AsyncMock(return_value=GenerationPlan(prompt_result="plan", flows=["flow"], user_prompt="test")),
        generate=AsyncMock(side_effect=[first, worse]),
    )
    checker = SimpleNamespace(check=AsyncMock(side_effect=[_blocking_result(0), _blocking_result(0, 1)]))
    created = SimpleNamespace(test_id="saved", test_name="name", test_type=TType.E2E, test={})
    tests = SimpleNamespace(create=AsyncMock(return_value=created))
    use_case = BaseGenerateTestUseCase(
        tests,
        pipeline,
        checker,
        retry_policy=RetryPolicy(enabled=True, max_attempts=2),
    )

    result = await use_case.execute(GenerateTestCommand(user_id=1, prompt="test"))

    assert pipeline.generate.await_count == 2
    saved_test = tests.create.await_args.args[0].test
    assert [item["scenario_name"] for item in saved_test["scenarios"]] == ["valid"]
    assert result.test_id == "saved"
