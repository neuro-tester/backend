"""Нормализаторы сгенерированного теста.

`normalize_test_request_targets` до этой миграции не вызывался нигде, хотя
документация утверждала обратное. Теперь он в конвейере, поэтому его поведение
зафиксировано тестами.
"""

from src.application.use_cases.normalize_tests import (
    normalize_test_credentials,
    normalize_test_request_targets,
)


def _test_with_steps(*steps, scenario_extra=None):
    scenario = {"scenario_name": "s", "steps": list(steps)}
    scenario.update(scenario_extra or {})
    return {"scenarios": [scenario]}


class TestNormalizeRequestTargets:
    def test_request_path_wins_and_is_removed(self):
        result = normalize_test_request_targets(
            _test_with_steps({"method": "get", "path": "/wrong", "request": {"path": "/users/1"}})
        )
        step = result["scenarios"][0]["steps"][0]
        assert step["path"] == "/users/1"
        assert step["method"] == "GET"
        assert "path" not in step["request"]

    def test_step_path_used_when_request_path_missing(self):
        result = normalize_test_request_targets(
            _test_with_steps({"method": "post", "path": "/users", "request": {}})
        )
        assert result["scenarios"][0]["steps"][0]["path"] == "/users"

    def test_invalid_request_path_falls_back_to_step_path(self):
        # "users/1" без ведущего слэша не считается валидным путём.
        result = normalize_test_request_targets(
            _test_with_steps({"method": "GET", "path": "/users/1", "request": {"path": "users/1"}})
        )
        assert result["scenarios"][0]["steps"][0]["path"] == "/users/1"

    def test_previous_test_supplies_missing_method_and_path(self):
        previous = _test_with_steps({"method": "DELETE", "path": "/carts/9", "request": {}})
        result = normalize_test_request_targets(
            _test_with_steps({"method": "НЕ_МЕТОД", "path": "описание", "request": {}}),
            previous_test=previous,
        )
        step = result["scenarios"][0]["steps"][0]
        assert step["method"] == "DELETE"
        assert step["path"] == "/carts/9"

    def test_request_key_is_created_when_absent(self):
        result = normalize_test_request_targets(_test_with_steps({"method": "GET", "path": "/ping"}))
        assert result["scenarios"][0]["steps"][0]["request"] == {}

    def test_input_is_not_mutated(self):
        original = _test_with_steps({"method": "get", "path": "/a", "request": {"path": "/b"}})
        normalize_test_request_targets(original)
        assert original["scenarios"][0]["steps"][0]["request"]["path"] == "/b"
        assert original["scenarios"][0]["steps"][0]["method"] == "get"

    def test_empty_test_survives(self):
        assert normalize_test_request_targets({"scenarios": []}) == {"scenarios": []}


class TestNormalizeCredentials:
    def test_same_credentials_within_scenario_stay_equal(self):
        # Регистрация и login внутри одного сценария должны совпасть.
        result = normalize_test_credentials(
            _test_with_steps(
                {"request": {"body": {"email": "test@example.com", "password": "Pass123"}}},
                {"request": {"body": {"email": "test@example.com", "password": "Pass123"}}},
            )
        )
        first, second = result["scenarios"][0]["steps"]
        assert first["request"]["body"]["email"] == second["request"]["body"]["email"]
        assert first["request"]["body"]["password"] == second["request"]["body"]["password"]
        assert first["request"]["body"]["email"] != "test@example.com"

    def test_different_scenarios_get_different_emails(self):
        test = {
            "scenarios": [
                {"steps": [{"request": {"body": {"email": "test@example.com"}}}]},
                {"steps": [{"request": {"body": {"email": "test@example.com"}}}]},
            ]
        }
        result = normalize_test_credentials(test)
        first = result["scenarios"][0]["steps"][0]["request"]["body"]["email"]
        second = result["scenarios"][1]["steps"][0]["request"]["body"]["email"]
        assert first != second

    def test_placeholders_are_preserved(self):
        result = normalize_test_credentials(
            _test_with_steps({"request": {"body": {"email": "{{user_email}}"}}})
        )
        assert result["scenarios"][0]["steps"][0]["request"]["body"]["email"] == "{{user_email}}"

    def test_username_that_looks_like_email_is_treated_as_email_value(self):
        result = normalize_test_credentials(
            _test_with_steps({"request": {"body": {"username": "a@b.com"}}})
        )
        # username со значением-email не переписывается как username.
        assert result["scenarios"][0]["steps"][0]["request"]["body"]["username"] == "a@b.com"

    def test_header_style_keys_are_normalized(self):
        result = normalize_test_credentials(
            _test_with_steps({"request": {"body": {"E-Mail": "x@y.com"}}})
        )
        assert result["scenarios"][0]["steps"][0]["request"]["body"]["E-Mail"] != "x@y.com"

    def test_nested_lists_are_walked(self):
        result = normalize_test_credentials(
            _test_with_steps({"request": {"body": {"users": [{"email": "a@b.com"}]}}})
        )
        assert result["scenarios"][0]["steps"][0]["request"]["body"]["users"][0]["email"] != "a@b.com"

    def test_input_is_not_mutated(self):
        original = _test_with_steps({"request": {"body": {"email": "test@example.com"}}})
        normalize_test_credentials(original)
        assert original["scenarios"][0]["steps"][0]["request"]["body"]["email"] == "test@example.com"


class TestNormalizerComposition:
    def test_pipeline_order_matches_use_case(self):
        # Тот же порядок, что и в BaseGenerateTestUseCase._normalize.
        raw = _test_with_steps(
            {"method": "post", "path": "/x", "request": {"path": "/register", "body": {"email": "t@e.com"}}}
        )
        result = normalize_test_request_targets(normalize_test_credentials(raw))
        step = result["scenarios"][0]["steps"][0]
        assert step["path"] == "/register"
        assert step["method"] == "POST"
        assert step["request"]["body"]["email"] != "t@e.com"
