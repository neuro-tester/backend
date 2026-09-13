"""Детерминированная проверка сгенерированного теста против OpenAPI.

Валидатор заменяет часть работы LLM-чекера точными и воспроизводимыми
замечаниями, поэтому его поведение должно быть однозначным.
"""

import json

import pytest

from src.domain.services.openapi_index import build_index
from src.domain.entities.tests import TestType as TType
from src.domain.services.test_contract_validator import validate_generated_test

SPEC = {
    "openapi": "3.0.0",
    "components": {
        "schemas": {
            "UserCreate": {
                "type": "object",
                "required": ["email", "password"],
                "properties": {
                    "email": {"type": "string"},
                    "password": {"type": "string"},
                    "nickname": {"type": "string"},
                },
            }
        }
    },
    "paths": {
        "/users": {
            "post": {
                "operationId": "createUser",
                "requestBody": {
                    "content": {"application/json": {"schema": {"$ref": "#/components/schemas/UserCreate"}}}
                },
                "responses": {"201": {"description": "created"}},
            },
            "get": {"operationId": "listUsers", "responses": {"200": {"description": "ok"}}},
        },
        "/users/{user_id}": {
            "get": {"operationId": "getUser", "responses": {"200": {"description": "ok"}}},
            "delete": {"operationId": "deleteUser", "responses": {"204": {"description": "no content"}}},
        },
    },
}


@pytest.fixture
def index():
    return build_index([json.dumps(SPEC)])


def _test_of(*steps, shared_data=None):
    return {"scenarios": [{"scenario_name": "s", "shared_data": shared_data or {}, "steps": list(steps)}]}


def _types(result):
    return [issue["type"] for issue in result["issues"]]


class TestIndexResolution:
    def test_ref_is_resolved_into_required_fields(self, index):
        operation = index.find("POST", "/users")
        assert operation is not None
        assert operation.required_body_fields() == {"email", "password"}

    def test_templated_path_matches_concrete_value(self, index):
        assert index.find("GET", "/users/42") is not None
        assert index.find("GET", "/users/{{created_id}}") is not None

    def test_trailing_slash_and_query_are_tolerated(self, index):
        assert index.find("GET", "/users/") is not None
        assert index.find("GET", "/users?limit=10") is not None

    def test_method_is_case_insensitive(self, index):
        assert index.find("get", "/users") is not None

    def test_unknown_target_is_not_found(self, index):
        assert index.find("PATCH", "/users") is None
        assert index.find("GET", "/orders") is None


class TestValidation:
    def test_valid_test_produces_no_issues(self, index):
        result = validate_generated_test(
            _test_of(
                {
                    "method": "POST",
                    "path": "/users",
                    "request": {"body": {"email": "a@b.com", "password": "Secret1!"}},
                    "extract_to_shared_data": {"user_id": "id"},
                },
                {"method": "GET", "path": "/users/{{user_id}}", "request": {}},
            ),
            index,
        )
        assert result["status"] == "ok"
        assert result["issues"] == []

    def test_unknown_endpoint_is_blocking(self, index):
        result = validate_generated_test(
            _test_of({"method": "POST", "path": "/invented", "request": {}}), index
        )
        assert _types(result) == ["endpoint_not_in_spec"]
        assert result["issues"][0]["severity"] == "blocking"

    def test_missing_required_body_field(self, index):
        result = validate_generated_test(
            _test_of({"method": "POST", "path": "/users", "request": {"body": {"email": "a@b.com"}}}), index
        )
        assert _types(result) == ["missing_required_body_field"]
        assert "password" in result["issues"][0]["description"]

    def test_optional_field_absence_is_fine(self, index):
        result = validate_generated_test(
            _test_of(
                {"method": "POST", "path": "/users", "request": {"body": {"email": "a@b.com", "password": "x"}}}
            ),
            index,
        )
        assert result["issues"] == []

    def test_placeholder_used_before_extraction(self, index):
        result = validate_generated_test(
            _test_of({"method": "GET", "path": "/users/{{user_id}}", "request": {}}), index
        )
        assert "placeholder_used_before_extraction" in _types(result)

    def test_placeholder_declared_in_shared_data_is_accepted(self, index):
        result = validate_generated_test(
            _test_of(
                {"method": "GET", "path": "/users/{{user_id}}", "request": {}},
                shared_data={"user_id": "1"},
            ),
            index,
        )
        assert result["issues"] == []

    def test_extract_to_shared_data_as_list_is_accepted(self, index):
        result = validate_generated_test(
            _test_of(
                {"method": "POST", "path": "/users",
                 "request": {"body": {"email": "a@b.com", "password": "x"}},
                 "extract_to_shared_data": ["user_id"]},
                {"method": "DELETE", "path": "/users/{{user_id}}", "request": {}},
            ),
            index,
        )
        assert result["issues"] == []

    def test_russian_description_instead_of_value(self, index):
        result = validate_generated_test(
            _test_of(
                {
                    "method": "GET",
                    "path": "/users/1",
                    "request": {"headers": {"Authorization": "Токен авторизации пользователя"}},
                }
            ),
            index,
        )
        assert "descriptive_value_instead_of_data" in _types(result)

    def test_plain_russian_text_without_markers_is_allowed(self, index):
        # Обычное русское значение - это данные, а не описание-заглушка.
        result = validate_generated_test(
            _test_of(
                {
                    "method": "POST",
                    "path": "/users",
                    "request": {"body": {"email": "a@b.com", "password": "x", "nickname": "Иван"}},
                }
            ),
            index,
        )
        assert result["issues"] == []

    def test_unknown_endpoint_suppresses_further_step_checks(self, index):
        # Без операции проверять body и placeholder бессмысленно - не шумим.
        result = validate_generated_test(
            _test_of({"method": "POST", "path": "/invented", "request": {"body": {}}}), index
        )
        assert len(result["issues"]) == 1


class TestDegradedInputs:
    def test_missing_index_skips_validation(self):
        result = validate_generated_test(_test_of({"method": "GET", "path": "/whatever"}), None)
        assert result["status"] == "ok"
        assert result["issues"] == []

    def test_empty_index_skips_validation(self):
        result = validate_generated_test(_test_of({"method": "GET", "path": "/whatever"}), build_index([]))
        assert result["status"] == "ok"

    def test_unparsable_spec_file_is_ignored(self):
        index = build_index([b"not json at all", json.dumps(SPEC)])
        assert len(index) == 4

    def test_malformed_test_structure_is_rejected(self, index):
        assert validate_generated_test({}, index)["issues"]
        assert validate_generated_test({"scenarios": "oops"}, index)["issues"]
        assert validate_generated_test({"scenarios": [{"steps": ["oops"]}]}, index)["issues"]


class TestScenarioShapeByType:
    """Проверка длины сценария против профиля вида тестирования.

    Без явного test_type правило длины не применяется: вызывающий код о видах
    ничего не сказал, и придумывать за него профиль нельзя.
    """

    def test_length_is_not_checked_without_test_type(self, index):
        result = validate_generated_test(_test_of({"method": "GET", "path": "/users"}), index)

        assert not any(issue["type"] == "scenario_length_mismatch" for issue in result["issues"])

    def test_single_step_is_valid_for_unit(self, index):
        result = validate_generated_test(
            _test_of({"method": "GET", "path": "/users"}), index, TType.UNIT
        )

        assert not any(issue["type"] == "scenario_length_mismatch" for issue in result["issues"])

    def test_single_step_is_too_short_for_e2e(self, index):
        result = validate_generated_test(
            _test_of({"method": "GET", "path": "/users"}), index, TType.E2E
        )

        issues = [issue for issue in result["issues"] if issue["type"] == "scenario_length_mismatch"]
        assert len(issues) == 1
        assert issues[0]["severity"] == "blocking"

    def test_chain_is_too_long_for_unit(self, index):
        result = validate_generated_test(
            _test_of(
                {"method": "GET", "path": "/users"},
                {"method": "GET", "path": "/users"},
                {"method": "GET", "path": "/users"},
            ),
            index,
            TType.UNIT,
        )

        issues = [issue for issue in result["issues"] if issue["type"] == "scenario_length_mismatch"]
        assert len(issues) == 1
        assert "ровно 1" in issues[0]["planned_reference"]

    def test_two_steps_fit_integration(self, index):
        result = validate_generated_test(
            _test_of({"method": "GET", "path": "/users"}, {"method": "GET", "path": "/users"}),
            index,
            TType.INTEGRATION,
        )

        assert not any(issue["type"] == "scenario_length_mismatch" for issue in result["issues"])


@pytest.mark.parametrize("test", [{}, {"scenarios": []}, {"scenarios": [None]}, {"scenarios": [{"steps": []}]}])
def test_invalid_structure_is_rejected_without_spec(test):
    result = validate_generated_test(test, None, TType.E2E)
    assert any(issue["type"] == "invalid_structure" for issue in result["issues"])


def test_scenario_length_is_checked_without_spec():
    result = validate_generated_test(_test_of({"method": "GET", "path": "/users"}), None, TType.E2E)
    assert "scenario_length_mismatch" in _types(result)
