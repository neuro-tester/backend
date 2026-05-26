from copy import deepcopy
from typing import Any


HTTP_METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"}
EMAIL_KEYS = {"email", "mail", "e_mail"}
PASSWORD_KEYS = {"password", "passwd", "pass", "confirm_password", "password_confirmation", "new_password"}
USERNAME_KEYS = {"username", "user_name", "login"}


def _is_valid_path(path: Any) -> bool:
    return isinstance(path, str) and path.strip().startswith("/")


def _is_valid_method(method: Any) -> bool:
    return isinstance(method, str) and method.strip().upper() in HTTP_METHODS


def _previous_steps_by_position(previous_test: dict[str, Any] | None) -> dict[tuple[int, int], dict[str, Any]]:
    if not previous_test:
        return {}

    previous_steps: dict[tuple[int, int], dict[str, Any]] = {}
    for scenario_index, scenario in enumerate(previous_test.get("scenarios", [])):
        for step_index, step in enumerate(scenario.get("steps", [])):
            previous_steps[(scenario_index, step_index)] = step
    return previous_steps


def normalize_test_request_targets(
        test: dict[str, Any],
        previous_test: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Синхронизирует HTTP method/path в шагах теста перед сохранением.

    JSON-агент иногда возвращает разные значения в step.path и request.path.
    Executor использует step.path, поэтому request.path удаляется как дубль.
    """
    normalized = deepcopy(test)
    previous_steps = _previous_steps_by_position(previous_test)

    for scenario_index, scenario in enumerate(normalized.get("scenarios", [])):
        for step_index, step in enumerate(scenario.get("steps", [])):
            request = step.setdefault("request", {})
            previous_step = previous_steps.get((scenario_index, step_index), {})
            previous_request = previous_step.get("request") or {}

            method = step.get("method")
            if not _is_valid_method(method):
                method = previous_step.get("method")
            if _is_valid_method(method):
                step["method"] = method.strip().upper()

            request_path = request.get("path")
            step_path = step.get("path")
            previous_path = previous_request.get("path") or previous_step.get("path")

            if _is_valid_path(request_path):
                path = request_path.strip()
            elif _is_valid_path(step_path):
                path = step_path.strip()
            elif _is_valid_path(previous_path):
                path = previous_path.strip()
            else:
                path = step_path or request_path or ""

            step["path"] = path
            request.pop("path", None)

    return normalized


def _is_placeholder(value: Any) -> bool:
    return isinstance(value, str) and "{{" in value and "}}" in value


def _normalized_key(key: Any) -> str:
    return str(key).strip().lower().replace("-", "_")


def _looks_like_email(value: Any) -> bool:
    return isinstance(value, str) and "@" in value and "." in value.rsplit("@", 1)[-1]


def _walk_and_replace_credentials(value: Any, scenario_index: int, state: dict[str, Any]) -> Any:
    if isinstance(value, list):
        return [_walk_and_replace_credentials(item, scenario_index, state) for item in value]

    if not isinstance(value, dict):
        return value

    result = {}
    for key, nested_value in value.items():
        normalized_key = _normalized_key(key)
        if _is_placeholder(nested_value):
            result[key] = nested_value
            continue

        if normalized_key in EMAIL_KEYS and isinstance(nested_value, str):
            email_map = state.setdefault("emails", {})
            if nested_value not in email_map:
                email_index = len(email_map) + 1
                email_map[nested_value] = f"iat_s{scenario_index + 1}_{email_index}@example.com"
            result[key] = email_map[nested_value]
            continue

        if normalized_key in PASSWORD_KEYS and isinstance(nested_value, str):
            password_map = state.setdefault("passwords", {})
            if nested_value not in password_map:
                password_index = len(password_map) + 1
                password_map[nested_value] = f"IatPassS{scenario_index + 1}_{password_index}!2026"
            result[key] = password_map[nested_value]
            continue

        if normalized_key in USERNAME_KEYS and isinstance(nested_value, str) and not _looks_like_email(nested_value):
            username_map = state.setdefault("usernames", {})
            if nested_value not in username_map:
                username_index = len(username_map) + 1
                username_map[nested_value] = f"iat_user_s{scenario_index + 1}_{username_index}"
            result[key] = username_map[nested_value]
            continue

        result[key] = _walk_and_replace_credentials(nested_value, scenario_index, state)
    return result


def normalize_test_credentials(test: dict[str, Any]) -> dict[str, Any]:
    """
    Делает статические учетные данные уникальными по сценариям.

    LLM часто повторяет test@example.com/TestPassword123 во всех сценариях.
    Для регистрации это ломает следующие сценарии конфликтом email, поэтому
    одинаковые статические email/password/username заменяются на стабильные
    значения вида iat_sN_M@example.com. Внутри одного сценария одинаковые
    исходные значения заменяются одинаково, чтобы registration и login совпадали.
    """
    normalized = deepcopy(test)

    for scenario_index, scenario in enumerate(normalized.get("scenarios", [])):
        state: dict[str, Any] = {}
        normalized["scenarios"][scenario_index] = _walk_and_replace_credentials(
            scenario,
            scenario_index,
            state,
        )

    return normalized
