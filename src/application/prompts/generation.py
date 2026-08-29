"""Инструкции для scenario-агента: общие, по видам тестирования и для перегенерации."""

from typing import Any

from src.domain.entities.tests import TestType

CHECKER_PREVENTION_INSTRUCTIONS = (
    "Preventive quality-checker instructions for scenario generation:\n"
    "1. Перед выводом каждого шага проверь, что method/path существуют в предоставленном контексте спецификации.\n"
    "2. Копируй path буквально из спецификации; path-параметры записывай как {{variable}}, а не русским описанием и не одинарными {variable}.\n"
    "3. request.body/query_params/headers должны содержать только поля из request schema или явно заданные во входном сценарии.\n"
    "4. Не используй русские описания вместо данных: 'Идентификатор корзины', 'ID товара', 'Токен авторизации' запрещены в path/body/query/header.\n"
    "5. Каждый {{variable}} должен быть создан раньше в этом же сценарии через extract_to_shared_data или задан в shared_data как placeholder.\n"
    "6. Если нужен login, по возможности сначала добавь регистрацию/создание аккаунта; данные регистрации и login должны совпадать.\n"
    "7. Для авторизованных шагов явно извлекай токен и передавай Authorization: Bearer {{token}}, если спецификация использует Bearer.\n"
    "8. response и response_status_code оставляй null: их заполняет executor после выполнения.\n"
    "9. expected_status_code указывай конкретным HTTP-кодом, соответствующим позитивному или негативному сценарию.\n"
    "10. Покрытие позитивных/негативных кейсов желательно, но важнее исполнимость: дополнительные проверочные запросы допустимы, если они валидны по спецификации и используют корректные данные.\n"
    "11. Если сомневаешься между полнотой покрытия и точностью контракта, выбирай точность контракта: меньше тестов лучше, чем выдуманные path/body/header.\n"
    "12. Для POST/PUT/PATCH с requestBody.required/properties обязательно заполни body всеми обязательными полями. Пустой body допустим только для endpoint без requestBody или для явного негативного кейса отсутствия body.\n"
    "13. Для позитивного создания/изменения сущности сначала найди requestBody schema в контексте и выпиши конкретный body с валидными значениями.\n"
    "14. Если создаешь несколько аккаунтов, email/username должны быть уникальными в каждом сценарии. Не используй один и тот же test@example.com во всех сценариях. При этом registration и login внутри одного сценария должны использовать одинаковые email/password.\n"
)

_UNIT_INSTRUCTIONS = (
    "Режим генерации: UNIT.\n"
    "- Один сценарий проверяет ровно один endpoint. В steps должен быть один основной шаг.\n"
    "- Исключение: если endpoint требует авторизации, допускается минимальная преамбула "
    "(регистрация и/или login) перед основным шагом. Больше подготовительных шагов добавлять нельзя.\n"
    "- Не строй цепочки create -> read -> update: каждая операция проверяется отдельным сценарием.\n"
    "- Для одного endpoint сделай несколько сценариев: позитивный, отсутствие обязательных полей, "
    "невалидный тип значения, граничные значения параметров, запрос без авторизации.\n"
    "- expected_status_code должен точно отражать проверяемый случай (200/201 для позитивного, "
    "400/401/404/422 для негативных).\n"
)

_INTEGRATION_INSTRUCTIONS = (
    "Режим генерации: INTEGRATION.\n"
    "- Сценарий проверяет связку эндпоинтов в пределах одного ресурса или одной пары ресурсов.\n"
    "- Длина сценария: от 2 до 5 шагов. Более длинные пользовательские маршруты - это e2e, здесь они не нужны.\n"
    "- Основной паттерн: создать сущность, прочитать ее, изменить, удалить, проверить отсутствие.\n"
    "- Обязательно используй extract_to_shared_data, чтобы идентификатор созданной сущности "
    "переходил в следующие шаги через {{placeholder}}.\n"
    "- Проверяй согласованность данных между шагами: то, что записали, должно читаться обратно.\n"
    "- Сквозные бизнес-потоки через несколько доменов не строй.\n"
)

_E2E_INSTRUCTIONS = (
    "Режим генерации: E2E.\n"
    "- Сценарий воспроизводит полный пользовательский путь через несколько ресурсов.\n"
    "- Включай подготовку данных, основное действие, проверки результата и релевантные "
    "негативные/пограничные шаги.\n"
    "- Состояние передается между шагами через extract_to_shared_data и {{placeholder}}.\n"
)

TYPE_INSTRUCTIONS: dict[TestType, str] = {
    TestType.UNIT: _UNIT_INSTRUCTIONS,
    TestType.INTEGRATION: _INTEGRATION_INSTRUCTIONS,
    TestType.E2E: _E2E_INSTRUCTIONS,
}

REGENERATION_REQUIREMENTS = (
    "\n\nТребования к перегенерации:\n"
    "- Не сокращай покрытие positive/negative сценариев, если это можно сделать без выдуманных endpoint/path/body-полей.\n"
    "- Исправь extract_to_shared_data и все placeholder-подстановки.\n"
    "- Используй одинаковые учетные данные регистрации и login.\n"
    "- Используй только корректные endpoint path, method и request-поля из спецификации.\n"
    "- Для POST/PUT/PATCH с requestBody.required/properties заполни все обязательные поля body валидными значениями или {{placeholder}}.\n"
    "- Для авторизованных запросов извлекай token и передавай Authorization: Bearer {{token}}.\n"
    "- Для каждого {{variable}} должен быть предыдущий шаг с extract_to_shared_data, который создаёт эту переменную.\n"
    "- Нельзя использовать русские описания как значения path/body/header: используй реальные статические значения или {{placeholder}}.\n"
    "- Нельзя использовать endpoint checkout/cart/item/product с ID, который уже был слит, удалён или не был создан.\n"
    "- Если checker указал конкретный scenario_index/step_index по contract/data/auth ошибке, исправь именно этот сценарий и шаг, но не удаляй остальные валидные сценарии.\n"
    "- Перед финальным ответом сделай внутреннюю проверку: все method/path существуют в спецификации, body-поля совпадают со schema, expected_status_code соответствует позитивному или негативному кейсу."
)


def type_instructions(test_type: TestType) -> str:
    """Инструкции, специфичные для вида тестирования."""
    return TYPE_INSTRUCTIONS.get(test_type, _E2E_INSTRUCTIONS)


def build_scenario_generation_prompt(regeneration_prompt: str | None = None) -> str:
    """Собирает превентивные инструкции и, при наличии, замечания прошлой проверки."""
    if not regeneration_prompt:
        return CHECKER_PREVENTION_INSTRUCTIONS
    return f"{CHECKER_PREVENTION_INSTRUCTIONS}\n\nКонкретные замечания прошлой проверки:\n{regeneration_prompt}"


def build_regeneration_prompt(summary: str, issues: list[dict[str, Any]], attempt_number: int) -> str:
    """Формирует промт перегенерации по блокирующим замечаниям чекера."""
    issue_lines = [
        (
            f"{index}. type={issue.get('type')}; "
            f"scenario_index={issue.get('scenario_index')}; "
            f"step_index={issue.get('step_index')}; "
            f"description={issue.get('description')}; "
            f"expected={issue.get('planned_reference')}; "
            f"actual={issue.get('generated_reference')}"
        )
        for index, issue in enumerate(issues[:10], start=1)
    ]

    return (
        f"Перегенерируй сценарии и JSON, исправив замечания quality-checker. Попытка перегенерации: {attempt_number}.\n"
        f"Summary: {summary}\n"
        "Issues:\n"
        + "\n".join(issue_lines)
        + REGENERATION_REQUIREMENTS
    )
