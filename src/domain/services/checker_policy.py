"""Политика разделения замечаний quality-checker на блокирующие и мягкие.

Чистый модуль без I/O: вынесен из `GenerateE2ETestUseCase`, чтобы правила
классификации можно было проверить тестами.

Приоритет источников:

1. Явное поле `severity` в issue (`blocking` / `soft`) - если чекер его вернул.
2. Тип issue из `SOFT_ISSUE_TYPES`.
3. Подстрочные маркеры - последний рубеж. Они неточны по своей природе:
   решение принимается по совпадению подстроки в свободном тексте LLM.
"""

import logging
from typing import Any

logger = logging.getLogger(__name__)

BLOCKING_SEVERITIES = {"blocking", "critical", "high", "error", "блокирующая", "блокирующий"}
SOFT_SEVERITIES = {"soft", "minor", "low", "info", "warning", "мягкая", "мягкий"}

SOFT_ISSUE_TYPES = {
    "coverage_gap",
    "insufficient_coverage",
    "missing_step",
    "extra_step",
    "logic_error",
}

# Подмножество мягких типов, которое можно поднять до блокирующего политикой
# GENERATION_RETRY_ON_COVERAGE_GAP. Пропущенные и лишние шаги сюда не входят:
# они мягкие по другой причине - тест остается исполнимым.
COVERAGE_ISSUE_TYPES = {
    "coverage_gap",
    "insufficient_coverage",
}

SOFT_ISSUE_MARKERS = (
    "недостаточное покрытие",
    "непокрыт",
    "покрыт",
    "happy path",
    "негативн",
    "пограничн",
    "coverage",
    "лишний шаг",
    "лишние шаги",
    "extra step",
    "missing step",
    "пропущен",
    "пропуски",
    "отсутствует шаг",
)

BLOCKING_ISSUE_MARKERS = (
    "неверный endpoint",
    "неверный path",
    "неверный method",
    "неправильный endpoint",
    "неправильный path",
    "неправильный method",
    "endpoint не найден",
    "path не найден",
    "не существует",
    "не соответствует спецификации",
    "вне спецификации",
    "придуман",
    "несуществующий endpoint",
    "несуществующий path",
    "request.path",
    "неверные имена полей",
    "неверное поле",
    "лишнее поле",
    "отсутствует обязательное поле",
    "обязательное поле",
    "schema",
    "body field",
    "query field",
    "header field",
    "placeholder",
    "extract_to_shared_data",
    "не извлекается",
    "не создана переменная",
    "нет шага, который",
    "идентификатор",
    "id не",
    "token",
    "токен",
    "authorization",
    "авторизац",
    "login без",
    "регистрац",
    "русск",
    "описани",
    "невалидн",
    "invalid",
    "wrong",
    "unknown",
)

ISSUE_TEXT_KEYS = ("type", "description", "planned_reference", "generated_reference")


def checker_found_issues(checker_result: Any) -> bool:
    """Вернул ли чекер структуру со статусом issues_found."""
    return isinstance(checker_result, dict) and checker_result.get("status") == "issues_found"


def issue_text(issue: dict[str, Any]) -> str:
    """Склеивает текстовые поля issue в одну строку в нижнем регистре."""
    return " ".join(str(issue.get(key) or "").lower() for key in ISSUE_TEXT_KEYS)


def has_blocking_marker(issue: dict[str, Any]) -> bool:
    text = issue_text(issue)
    return any(marker in text for marker in BLOCKING_ISSUE_MARKERS)


def explicit_severity(issue: dict[str, Any]) -> bool | None:
    """Блокирующая ли issue по явному полю severity. None - поля нет или оно незнакомое."""
    severity = str(issue.get("severity") or "").strip().lower()
    if not severity:
        return None
    if severity in BLOCKING_SEVERITIES:
        return True
    if severity in SOFT_SEVERITIES:
        return False
    return None


def is_soft_nonblocking_issue(issue: dict[str, Any], coverage_is_blocking: bool = False) -> bool:
    """Можно ли пропустить issue без перегенерации.

    `coverage_is_blocking` поднимает замечания о покрытии до блокирующих. По
    умолчанию выключено: покрытие - вопрос полноты, а не исполнимости, и
    падать из-за него там, где тест рабочий, дороже, чем недобрать кейсов.
    Явный `severity` от чекера все равно имеет приоритет.
    """
    severity = explicit_severity(issue)
    if severity is not None:
        return not severity

    issue_type = str(issue.get("type") or "").strip().lower()
    if coverage_is_blocking and issue_type in COVERAGE_ISSUE_TYPES:
        return False

    if issue_type in SOFT_ISSUE_TYPES and not has_blocking_marker(issue):
        return True

    text = issue_text(issue)
    has_soft_marker = any(marker in text for marker in SOFT_ISSUE_MARKERS)
    return has_soft_marker and not has_blocking_marker(issue)


def blocking_issues(checker_result: Any, coverage_is_blocking: bool = False) -> list[dict[str, Any]]:
    """Отбирает замечания, требующие перегенерации."""
    if not checker_found_issues(checker_result):
        return []

    issues = checker_result.get("issues") or []
    if not isinstance(issues, list):
        return []

    return [
        issue
        for issue in issues
        if isinstance(issue, dict) and not is_soft_nonblocking_issue(issue, coverage_is_blocking)
    ]


def has_blocking_issues(checker_result: Any, coverage_is_blocking: bool = False) -> bool:
    return bool(blocking_issues(checker_result, coverage_is_blocking))


def merge_checker_results(*results: Any) -> dict[str, Any]:
    """Сливает несколько результатов проверки в один.

    Нужно, чтобы детерминированный валидатор и LLM-чекер выглядели для
    пайплайна перегенерации одинаково.
    """
    issues: list[dict[str, Any]] = []
    summaries: list[str] = []

    for result in results:
        if not isinstance(result, dict):
            continue
        result_issues = result.get("issues")
        if isinstance(result_issues, list):
            issues.extend(issue for issue in result_issues if isinstance(issue, dict))
        summary = result.get("summary")
        if isinstance(summary, str) and summary.strip():
            summaries.append(summary.strip())

    return {
        "status": "issues_found" if issues else "ok",
        "summary": " | ".join(summaries) if summaries else "Замечаний не найдено",
        "issues": issues,
    }


__all__ = [
    "BLOCKING_ISSUE_MARKERS",
    "COVERAGE_ISSUE_TYPES",
    "SOFT_ISSUE_MARKERS",
    "SOFT_ISSUE_TYPES",
    "blocking_issues",
    "checker_found_issues",
    "explicit_severity",
    "has_blocking_issues",
    "has_blocking_marker",
    "is_soft_nonblocking_issue",
    "issue_text",
    "merge_checker_results",
]
