"""Разворачивание профиля вида тестирования в инструкции для агентов.

Раньше `test_type` доходил только до scenario-агента. Первые два агента при
этом были зашиты под e2e ("архитектор сценариев сквозного тестирования",
"чем больше шагов, тем лучше"), поэтому UNIT-генерация получала на вход уже
готовые e2e-цепочки и превращалась в их обрезку.

Сами правила видов лежат в `domain.services.test_type_profiles`: на них
опираются и промты, и детерминированные проверки.
"""

from src.domain.entities.tests import TestType
from src.domain.services.test_type_profiles import (
    PROFILES,
    CoverageCase,
    TestTypeProfile,
    profile_for,
)


def _rules_block(title: str, rules: tuple[str, ...]) -> str:
    if not rules:
        return ""
    lines = "\n".join(f"- {rule}" for rule in rules)
    return f"\n{title}:\n{lines}\n"


def planning_brief(test_type: TestType | None) -> str:
    """Инструкция для prompt-агента и flow-control.

    Именно её не хватало: первые два агента планировали e2e-цепочки при любом
    запрошенном виде тестирования.
    """
    profile = profile_for(test_type)
    return (
        f"Вид тестирования: {profile.title.upper()}.\n"
        f"Цель: {profile.goal}\n"
        f"Длина одного сценария: {profile.step_range} шагов.\n"
        f"Целевое количество сценариев: {profile.scenario_range}.\n"
        f"{_rules_block('Правила планирования', profile.planning_rules)}"
        f"\nМатрица покрытия - пройди по ней для каждого проверяемого endpoint "
        f"и явно отметь пункты, неприменимые по спецификации:\n"
        f"{profile.coverage_matrix()}\n"
        "Не сокращай покрытие до одного happy path. Если класс покрытия неприменим, "
        "скажи об этом прямо, а не молча пропускай."
    )


def scenario_brief(test_type: TestType | None) -> str:
    """Инструкция для scenario-агента: планирование плюс правила оформления шагов."""
    profile = profile_for(test_type)
    return (
        f"{planning_brief(test_type)}\n"
        f"{_rules_block('Правила построения шагов', profile.scenario_rules)}"
        f"\nЖёсткое ограничение по длине: в каждом сценарии {profile.step_range} шагов. "
        "Правила длины из системного сообщения не отменяют это ограничение - "
        "здесь оно приоритетнее."
    )


def json_brief(test_type: TestType | None) -> str:
    """Инструкция для json-агента: он не должен менять форму сценариев под другой вид."""
    profile = profile_for(test_type)
    return (
        f"Вид тестирования: {profile.title.upper()}. "
        f"Ожидаемая длина сценария: {profile.step_range} шагов. "
        "Не объединяй и не разбивай сценарии, не добавляй и не удаляй шаги: "
        "структура уже соответствует виду тестирования."
    )


def checker_brief(test_type: TestType | None) -> str:
    """Инструкция для correct-checker: по какому виду он сверяет покрытие."""
    profile = profile_for(test_type)
    required = ", ".join(case.title for case in profile.required_cases())
    return (
        f"Вид тестирования: {profile.title.upper()}. "
        f"Ожидаемая длина сценария: {profile.step_range} шагов, "
        f"ожидаемое количество сценариев: {profile.scenario_range}.\n"
        f"Обязательные классы покрытия для этого вида: {required}.\n"
        "Несоответствие длины сценария виду тестирования - это issue типа "
        "\"logic_error\". Нехватка классов покрытия - issue типа \"coverage_gap\"."
    )


__all__ = [
    "PROFILES",
    "CoverageCase",
    "TestTypeProfile",
    "checker_brief",
    "json_brief",
    "planning_brief",
    "profile_for",
    "scenario_brief",
]
