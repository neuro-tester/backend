"""Профили видов тестирования - доменные правила, а не текст промта.

Здесь живет то, что отличает unit от integration и e2e: длина сценария,
целевое количество сценариев и матрица классов покрытия. На эти же правила
опираются детерминированные проверки (`test_contract_validator`,
`coverage_policy`), поэтому модуль лежит в domain, а не в prompts.

Разворачивание профиля в инструкцию для конкретного агента - в
`application/prompts/profiles.py`.
"""

from dataclasses import dataclass, field

from src.domain.entities.tests import TestType


@dataclass(frozen=True, slots=True)
class CoverageCase:
    """Класс проверок, который агент обязан рассмотреть по каждому endpoint."""

    key: str
    title: str
    expected_status: str
    required: bool = True


# Матрица покрытия. `required=False` означает «рассмотри и пропусти, если
# спецификация не позволяет», а не «можно молча не делать».
POSITIVE = CoverageCase("positive", "Позитивный happy path", "200/201/204")
MISSING_REQUIRED = CoverageCase("missing_required_field", "Отсутствует обязательное поле body", "400/422")
INVALID_TYPE = CoverageCase("invalid_type", "Неверный тип значения поля", "400/422")
BOUNDARY = CoverageCase("boundary", "Граничные значения параметров", "200/400")
UNAUTHORIZED = CoverageCase("unauthorized", "Без токена и с невалидным токеном", "401/403")
NOT_FOUND = CoverageCase("not_found", "Несуществующий идентификатор", "404")
READ_BACK = CoverageCase("read_back", "Согласованность данных после записи", "200")
GONE_AFTER_DELETE = CoverageCase("gone_after_delete", "Проверка состояния после удаления", "404")
FULL_JOURNEY = CoverageCase("full_journey", "Полный пользовательский путь через ресурсы", "2xx")


@dataclass(frozen=True, slots=True)
class TestTypeProfile:
    """Всё, что отличает один вид тестирования от другого."""

    test_type: TestType
    title: str
    goal: str
    min_steps: int
    max_steps: int
    min_scenarios: int
    max_scenarios: int
    coverage: tuple[CoverageCase, ...]
    planning_rules: tuple[str, ...] = field(default=())
    scenario_rules: tuple[str, ...] = field(default=())

    @property
    def step_range(self) -> str:
        if self.min_steps == self.max_steps:
            return f"ровно {self.min_steps}"
        return f"от {self.min_steps} до {self.max_steps}"

    @property
    def scenario_range(self) -> str:
        return f"от {self.min_scenarios} до {self.max_scenarios}"

    def required_cases(self) -> tuple[CoverageCase, ...]:
        return tuple(case for case in self.coverage if case.required)

    def coverage_matrix(self) -> str:
        """Матрица покрытия в виде нумерованного списка для промта."""
        lines = []
        for index, case in enumerate(self.coverage, start=1):
            marker = "ОБЯЗАТЕЛЬНО" if case.required else "по возможности"
            lines.append(
                f"{index}. [{marker}] {case.title} -> ожидаемый код {case.expected_status}"
            )
        return "\n".join(lines)


_UNIT = TestTypeProfile(
    test_type=TestType.UNIT,
    title="модульное (unit) тестирование API",
    goal=(
        "Изолированно проверить поведение одного endpoint: контракт запроса, "
        "валидацию входных данных и коды ответа."
    ),
    min_steps=1,
    max_steps=1,
    min_scenarios=4,
    max_scenarios=6,
    coverage=(POSITIVE, MISSING_REQUIRED, INVALID_TYPE, BOUNDARY, UNAUTHORIZED,
              CoverageCase("not_found", "Несуществующий идентификатор", "404", required=False)),
    planning_rules=(
        "Один сценарий проверяет ровно один endpoint. Не строй цепочки create -> read -> update.",
        "Для каждого endpoint запланируй отдельные сценарии на каждый применимый класс покрытия.",
        "Не объединяй проверки разных endpoint в один сценарий.",
        "Количество сценариев важнее длины: лучше шесть коротких, чем два длинных.",
    ),
    scenario_rules=(
        "В steps должен быть один основной шаг.",
        "Исключение: если endpoint требует авторизации, допускается минимальная преамбула "
        "(регистрация и/или login) перед основным шагом. Больше подготовительных шагов нельзя.",
        "expected_status_code должен точно отражать проверяемый класс покрытия.",
    ),
)

_INTEGRATION = TestTypeProfile(
    test_type=TestType.INTEGRATION,
    title="интеграционное тестирование API",
    goal=(
        "Проверить связку эндпоинтов в пределах одного ресурса или одной пары "
        "ресурсов: что записанное читается обратно, а удалённое исчезает."
    ),
    min_steps=2,
    max_steps=5,
    min_scenarios=4,
    max_scenarios=8,
    coverage=(POSITIVE, READ_BACK, GONE_AFTER_DELETE, UNAUTHORIZED, NOT_FOUND,
              CoverageCase("missing_required_field", "Отсутствует обязательное поле body", "400/422", required=False)),
    planning_rules=(
        "Сценарий охватывает один ресурс или одну пару связанных ресурсов.",
        "Основной паттерн: создать сущность, прочитать её, изменить, удалить, проверить отсутствие.",
        "Сквозные бизнес-потоки через несколько доменов не планируй - это e2e.",
    ),
    scenario_rules=(
        "Обязательно используй extract_to_shared_data, чтобы идентификатор созданной сущности "
        "переходил в следующие шаги через {{placeholder}}.",
        "Проверяй согласованность данных между шагами: записанное должно читаться обратно.",
    ),
)

_E2E = TestTypeProfile(
    test_type=TestType.E2E,
    title="сквозное (e2e) тестирование API",
    goal="Воспроизвести полный пользовательский путь через несколько ресурсов.",
    min_steps=4,
    max_steps=9,
    min_scenarios=4,
    max_scenarios=8,
    coverage=(POSITIVE, FULL_JOURNEY, READ_BACK, UNAUTHORIZED, NOT_FOUND, GONE_AFTER_DELETE,
              CoverageCase("missing_required_field", "Отсутствует обязательное поле body", "400/422", required=False)),
    planning_rules=(
        "Каждый сценарий - причинно-следственная цепочка действий, а не набор изолированных вызовов.",
        "Включай подготовку данных, основное действие, проверки результата и релевантные "
        "негативные/пограничные шаги.",
        "При наличии CRUD отдавай предпочтение полному жизненному циклу сущности.",
    ),
    scenario_rules=(
        "Состояние передаётся между шагами через extract_to_shared_data и {{placeholder}}.",
    ),
)

PROFILES: dict[TestType, TestTypeProfile] = {
    TestType.UNIT: _UNIT,
    TestType.INTEGRATION: _INTEGRATION,
    TestType.E2E: _E2E,
}


def profile_for(test_type: TestType | None) -> TestTypeProfile:
    """Профиль вида тестирования. Неизвестный вид трактуется как e2e."""
    return PROFILES.get(test_type, _E2E)

__all__ = [
    "PROFILES",
    "CoverageCase",
    "TestTypeProfile",
    "profile_for",
]
