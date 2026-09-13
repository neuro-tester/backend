"""Детерминированная проверка сгенерированного теста против OpenAPI.

Работает до обращения к LLM-чекеру и отдает issues в том же формате, поэтому
пайплайн перегенерации не отличает источник замечания. В отличие от LLM-чекера
результат воспроизводим, бесплатен и не зависит от формулировок на русском.
"""

import logging
import re
from typing import Any

from src.domain.services.test_type_profiles import profile_for
from src.domain.entities.tests import TestType
from src.domain.services.openapi_index import OpenApiIndex

logger = logging.getLogger(__name__)

PLACEHOLDER_PATTERN = re.compile(r"\{\{([^{}]+)\}\}")
CYRILLIC_PATTERN = re.compile(r"[а-яёА-ЯЁ]")

# Значения, которые агент иногда подставляет вместо реальных данных.
DESCRIPTIVE_VALUE_MARKERS = (
    "идентификатор",
    "токен",
    "значение",
    "описание",
    "полученн",
    "созданн",
    "авторизац",
)


def _issue(
    issue_type: str,
    description: str,
    scenario_index: int,
    step_index: int | None = None,
    planned_reference: str = "",
    generated_reference: str = "",
) -> dict[str, Any]:
    return {
        "type": issue_type,
        "severity": "blocking",
        "scenario_index": scenario_index,
        "step_index": step_index,
        "description": description,
        "planned_reference": planned_reference,
        "generated_reference": generated_reference,
    }


def _placeholders_in(value: Any) -> set[str]:
    """Собирает имена {{placeholder}} из произвольной вложенной структуры."""
    found: set[str] = set()
    if isinstance(value, str):
        found.update(name.strip() for name in PLACEHOLDER_PATTERN.findall(value))
    elif isinstance(value, dict):
        for nested in value.values():
            found |= _placeholders_in(nested)
    elif isinstance(value, list):
        for item in value:
            found |= _placeholders_in(item)
    return found


def _descriptive_strings(value: Any) -> list[str]:
    """Строки, похожие на русское описание вместо реального значения."""
    found: list[str] = []
    if isinstance(value, str):
        stripped = value.strip()
        if not stripped or PLACEHOLDER_PATTERN.search(stripped):
            return found
        lowered = stripped.lower()
        if CYRILLIC_PATTERN.search(stripped) and any(marker in lowered for marker in DESCRIPTIVE_VALUE_MARKERS):
            found.append(stripped)
    elif isinstance(value, dict):
        for nested in value.values():
            found.extend(_descriptive_strings(nested))
    elif isinstance(value, list):
        for item in value:
            found.extend(_descriptive_strings(item))
    return found


def _extracted_names(step: dict[str, Any]) -> set[str]:
    extract = step.get("extract_to_shared_data")
    if isinstance(extract, dict):
        return {str(key) for key in extract}
    if isinstance(extract, list):
        return {str(item) for item in extract}
    return set()


def _validate_step(
    operation_lookup: OpenApiIndex,
    scenario_index: int,
    step_index: int,
    step: dict[str, Any],
    available_placeholders: set[str],
) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    method = str(step.get("method") or "").strip().upper()
    path = str(step.get("path") or "").strip()
    target = f"{method} {path}".strip()

    operation = operation_lookup.find(method, path)
    if operation is None:
        issues.append(
            _issue(
                "endpoint_not_in_spec",
                f"Endpoint {target} отсутствует в спецификации",
                scenario_index,
                step_index,
                generated_reference=target,
            )
        )
        # Без операции остальные проверки шага смысла не имеют.
        return issues

    request = step.get("request") if isinstance(step.get("request"), dict) else {}
    body = request.get("body") if isinstance(request.get("body"), dict) else {}

    if method in {"POST", "PUT", "PATCH"} and operation.has_request_body():
        missing = operation.required_body_fields() - set(body)
        if missing:
            issues.append(
                _issue(
                    "missing_required_body_field",
                    f"В request.body шага {target} не заполнены обязательные поля: {sorted(missing)}",
                    scenario_index,
                    step_index,
                    planned_reference=str(sorted(operation.required_body_fields())),
                    generated_reference=str(sorted(body)),
                )
            )

    used = _placeholders_in(path) | _placeholders_in(request)
    undefined = used - available_placeholders
    if undefined:
        issues.append(
            _issue(
                "placeholder_used_before_extraction",
                f"Шаг {target} использует переменные {sorted(undefined)}, которые не создавались ранее",
                scenario_index,
                step_index,
                planned_reference=str(sorted(available_placeholders)),
                generated_reference=str(sorted(undefined)),
            )
        )

    descriptive = _descriptive_strings(path) + _descriptive_strings(request)
    if descriptive:
        issues.append(
            _issue(
                "descriptive_value_instead_of_data",
                f"Шаг {target} содержит русское описание вместо значения: {descriptive[:3]}",
                scenario_index,
                step_index,
                generated_reference=str(descriptive[:3]),
            )
        )

    return issues


def _validate_scenario_shape(
    scenario_index: int,
    steps: list[Any],
    test_type: TestType | None,
) -> list[dict[str, Any]]:
    """Проверяет длину сценария против профиля вида тестирования.

    Без этой проверки UNIT-режим ничем не отличался от e2e на выходе:
    инструкция про один шаг была только просьбой в промте.

    Без явного `test_type` проверка не выполняется: подставлять сюда профиль
    по умолчанию значило бы придумывать правило длины там, где вызывающий код
    о видах тестирования ничего не сказал.
    """
    if test_type is None:
        return []

    profile = profile_for(test_type)
    count = len(steps)
    if profile.min_steps <= count <= profile.max_steps:
        return []

    return [
        _issue(
            "scenario_length_mismatch",
            f"Сценарий содержит {count} шаг(ов), а для вида {profile.test_type} "
            f"ожидается {profile.step_range}",
            scenario_index,
            None,
            planned_reference=profile.step_range,
            generated_reference=str(count),
        )
    ]


def validate_generated_test(
    test: dict[str, Any],
    index: OpenApiIndex | None,
    test_type: TestType | None = None,
) -> dict[str, Any]:
    """Проверяет тест против спецификации и возвращает результат в формате чекера.

    Без индекса пропускается сверка маршрутов, но структура и длина сценариев
    проверяются независимо от наличия OpenAPI.
    """
    has_spec = index is not None and len(index) > 0

    scenarios = test.get("scenarios") if isinstance(test, dict) else None
    if not isinstance(scenarios, list) or not scenarios:
        return {"status": "issues_found", "summary": "Нет сценариев для проверки",
                "issues": [_issue("invalid_structure", "Отсутствует непустой список сценариев", 0)]}

    issues: list[dict[str, Any]] = []
    for scenario_index, scenario in enumerate(scenarios):
        if not isinstance(scenario, dict):
            issues.append(_issue("invalid_structure", "Некорректная структура сценария", scenario_index))
            continue

        shared_data = scenario.get("shared_data")
        available = {str(key) for key in shared_data} if isinstance(shared_data, dict) else set()

        steps = scenario.get("steps")
        if not isinstance(steps, list) or not steps:
            issues.append(_issue("invalid_structure", "В сценарии отсутствуют шаги", scenario_index))
            continue

        issues.extend(_validate_scenario_shape(scenario_index, steps, test_type))

        for step_index, step in enumerate(steps):
            if not isinstance(step, dict):
                issues.append(_issue("invalid_structure", "Некорректный шаг", scenario_index, step_index))
                continue
            if has_spec:
                issues.extend(_validate_step(index, scenario_index, step_index, step, available))
            available |= _extracted_names(step)

    logger.info("contract_validation_completed scenarios=%s issues=%s", len(scenarios), len(issues))
    if not issues:
        return {"status": "ok", "summary": "Тест соответствует спецификации" if has_spec else "Структура проверена; OpenAPI недоступна для сверки маршрутов", "issues": []}

    return {
        "status": "issues_found",
        "summary": f"Детерминированная проверка контракта нашла {len(issues)} проблем(ы)",
        "issues": issues,
    }


__all__ = ["validate_generated_test"]
