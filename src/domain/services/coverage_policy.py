"""Детерминированная оценка покрытия сгенерированного набора тестов.

Матрица покрытия в промте - это просьба. Здесь она становится измеримой:
модуль считает по готовому JSON, сколько классов покрытия реально закрыто, и
отдает замечания в том же формате, что и contract validator, поэтому пайплайн
перегенерации не отличает источник замечания.

Замечания имеют тип "coverage_gap" и по умолчанию мягкие: политика
GENERATION_RETRY_ON_COVERAGE_GAP решает, запускать ли из-за них перегенерацию.
"""

import logging
from typing import Any

from src.domain.services.test_type_profiles import profile_for
from src.domain.entities.tests import TestType

logger = logging.getLogger(__name__)

# Коды, по которым классифицируется намерение шага.
SUCCESS_CODES = frozenset({"200", "201", "202", "204"})
AUTH_CODES = frozenset({"401", "403"})
VALIDATION_CODES = frozenset({"400", "422"})
NOT_FOUND_CODES = frozenset({"404"})


def _issue(description: str, scenario_index: int | None, planned: str, generated: str) -> dict[str, Any]:
    return {
        "type": "coverage_gap",
        "severity": "soft",
        "scenario_index": scenario_index,
        "step_index": None,
        "description": description,
        "planned_reference": planned,
        "generated_reference": generated,
    }


def _scenarios(generated_test: Any) -> list[dict[str, Any]]:
    if not isinstance(generated_test, dict):
        return []
    scenarios = generated_test.get("scenarios")
    if not isinstance(scenarios, list):
        return []
    return [scenario for scenario in scenarios if isinstance(scenario, dict)]


def _steps(scenario: dict[str, Any]) -> list[dict[str, Any]]:
    steps = scenario.get("steps")
    if not isinstance(steps, list):
        return []
    return [step for step in steps if isinstance(step, dict)]


def _expected_code(step: dict[str, Any]) -> str:
    return str(step.get("expected_status_code") or "").strip()


def covered_cases(generated_test: Any) -> set[str]:
    """Какие классы покрытия встречаются в наборе тестов.

    Классификация идет по ожидаемому статус-коду шага: это единственный
    признак намерения, который есть в сгенерированной структуре и который
    не зависит от формулировок на естественном языке.
    """
    covered: set[str] = set()

    for scenario in _scenarios(generated_test):
        steps = _steps(scenario)
        codes = {_expected_code(step) for step in steps}

        if codes & SUCCESS_CODES:
            covered.add("positive")
        if codes & AUTH_CODES:
            covered.add("unauthorized")
        if codes & VALIDATION_CODES:
            covered.add("missing_required_field")
            covered.add("invalid_type")
            covered.add("boundary")
        if codes & NOT_FOUND_CODES:
            covered.add("not_found")

        methods = [str(step.get("method") or "").strip().upper() for step in steps]
        # Прочитали после записи: за создающим/изменяющим шагом идет GET.
        for index, method in enumerate(methods[:-1]):
            if method in {"POST", "PUT", "PATCH"} and "GET" in methods[index + 1:]:
                covered.add("read_back")
                break
        # Проверили отсутствие после удаления: за DELETE идет шаг, ждущий 404.
        for index, method in enumerate(methods[:-1]):
            if method == "DELETE":
                later_codes = {_expected_code(step) for step in steps[index + 1:]}
                if later_codes & NOT_FOUND_CODES:
                    covered.add("gone_after_delete")
                break

        if len({f"{step.get('method')} {step.get('path')}" for step in steps}) >= 4:
            covered.add("full_journey")

    return covered


def validate_coverage(generated_test: Any, test_type: TestType | None = None) -> dict[str, Any]:
    """Сверяет набор тестов с матрицей покрытия профиля.

    Returns:
        Результат в формате чекера: status, summary, issues.
    """
    profile = profile_for(test_type)
    scenarios = _scenarios(generated_test)
    issues: list[dict[str, Any]] = []

    if not scenarios:
        return {"status": "ok", "summary": "Покрытие не оценивалось: нет сценариев", "issues": []}

    if len(scenarios) < profile.min_scenarios:
        issues.append(
            _issue(
                f"Сценариев меньше целевого количества для вида {profile.test_type}: "
                f"{len(scenarios)} вместо {profile.scenario_range}",
                None,
                planned=profile.scenario_range,
                generated=str(len(scenarios)),
            )
        )

    covered = covered_cases(generated_test)
    missing = [case for case in profile.required_cases() if case.key not in covered]
    if missing:
        issues.append(
            _issue(
                "Не покрыты обязательные классы проверок: "
                + ", ".join(case.title for case in missing),
                None,
                planned=", ".join(case.key for case in profile.required_cases()),
                generated=", ".join(sorted(covered)) or "ничего",
            )
        )

    summary = (
        f"Покрытие {profile.test_type}: сценариев {len(scenarios)}, "
        f"классов покрыто {len(covered)}, не покрыто обязательных {len(missing)}"
    )
    logger.debug("coverage_validated test_type=%s issues=%s", profile.test_type, len(issues))

    return {
        "status": "issues_found" if issues else "ok",
        "summary": summary,
        "issues": issues,
    }


__all__ = ["covered_cases", "validate_coverage"]
