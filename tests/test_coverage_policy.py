from src.domain.entities.tests import TestType as TType
from src.domain.services.coverage_policy import covered_cases, validate_coverage


def _step(method: str, path: str, code: str) -> dict:
    return {
        "step_order": 1,
        "method": method,
        "path": path,
        "expected_status_code": code,
        "request": {"query_params": {}, "headers": {}, "body": {}},
        "extract_to_shared_data": {},
    }


def _scenario(*steps: dict) -> dict:
    return {"scenario_name": "s", "goal": "g", "steps": list(steps), "shared_data": {}}


def _test(*scenarios: dict) -> dict:
    return {"scenarios": list(scenarios)}


class TestCoveredCases:
    def test_success_code_marks_positive(self) -> None:
        covered = covered_cases(_test(_scenario(_step("GET", "/carts", "200"))))

        assert "positive" in covered

    def test_auth_code_marks_unauthorized(self) -> None:
        covered = covered_cases(_test(_scenario(_step("GET", "/carts", "401"))))

        assert "unauthorized" in covered

    def test_validation_code_marks_input_cases(self) -> None:
        covered = covered_cases(_test(_scenario(_step("POST", "/carts", "422"))))

        assert {"missing_required_field", "invalid_type", "boundary"} <= covered

    def test_not_found_code_is_detected(self) -> None:
        covered = covered_cases(_test(_scenario(_step("GET", "/carts/1", "404"))))

        assert "not_found" in covered

    def test_write_then_read_marks_read_back(self) -> None:
        covered = covered_cases(
            _test(_scenario(_step("POST", "/carts", "201"), _step("GET", "/carts/1", "200")))
        )

        assert "read_back" in covered

    def test_read_without_preceding_write_is_not_read_back(self) -> None:
        covered = covered_cases(
            _test(_scenario(_step("GET", "/carts", "200"), _step("GET", "/carts/1", "200")))
        )

        assert "read_back" not in covered

    def test_delete_then_404_marks_gone_after_delete(self) -> None:
        covered = covered_cases(
            _test(_scenario(_step("DELETE", "/carts/1", "204"), _step("GET", "/carts/1", "404")))
        )

        assert "gone_after_delete" in covered

    def test_delete_without_verification_is_not_gone_after_delete(self) -> None:
        covered = covered_cases(_test(_scenario(_step("DELETE", "/carts/1", "204"))))

        assert "gone_after_delete" not in covered

    def test_four_distinct_endpoints_mark_full_journey(self) -> None:
        covered = covered_cases(
            _test(
                _scenario(
                    _step("POST", "/auth/register", "201"),
                    _step("POST", "/auth/login", "200"),
                    _step("POST", "/carts", "201"),
                    _step("GET", "/carts/1", "200"),
                )
            )
        )

        assert "full_journey" in covered


class TestValidateCoverage:
    def test_empty_test_is_not_reported(self) -> None:
        result = validate_coverage(_test(), TType.UNIT)

        assert result["status"] == "ok"
        assert result["issues"] == []

    def test_happy_path_only_is_flagged(self) -> None:
        result = validate_coverage(
            _test(_scenario(_step("GET", "/carts", "200"))),
            TType.UNIT,
        )

        assert result["status"] == "issues_found"
        assert all(issue["type"] == "coverage_gap" for issue in result["issues"])

    def test_too_few_scenarios_is_flagged(self) -> None:
        result = validate_coverage(
            _test(_scenario(_step("GET", "/carts", "200"))),
            TType.UNIT,
        )

        assert any("Сценариев меньше" in issue["description"] for issue in result["issues"])

    def test_issues_are_soft_by_default(self) -> None:
        result = validate_coverage(
            _test(_scenario(_step("GET", "/carts", "200"))),
            TType.UNIT,
        )

        assert all(issue["severity"] == "soft" for issue in result["issues"])

    def test_full_unit_coverage_passes(self) -> None:
        scenarios = [
            _scenario(_step("POST", "/carts", "201")),
            _scenario(_step("POST", "/carts", "422")),
            _scenario(_step("GET", "/carts", "401")),
            _scenario(_step("GET", "/carts/999", "404")),
        ]
        result = validate_coverage(_test(*scenarios), TType.UNIT)

        assert result["status"] == "ok", result["issues"]

    def test_e2e_requires_a_full_journey(self) -> None:
        scenarios = [
            _scenario(_step("POST", "/carts", "201"), _step("GET", "/carts/1", "200")),
            _scenario(_step("GET", "/carts", "401")),
            _scenario(_step("GET", "/carts/999", "404")),
            _scenario(_step("DELETE", "/carts/1", "204"), _step("GET", "/carts/1", "404")),
        ]
        result = validate_coverage(_test(*scenarios), TType.E2E)

        assert result["status"] == "issues_found"
        assert any("Полный пользовательский путь" in issue["description"] for issue in result["issues"])

    def test_summary_reports_counts(self) -> None:
        result = validate_coverage(_test(_scenario(_step("GET", "/carts", "200"))), TType.E2E)

        assert "сценариев 1" in result["summary"]
