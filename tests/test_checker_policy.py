"""Классификация замечаний quality-checker на блокирующие и мягкие.

Эти правила были эвристиками внутри `GenerateE2ETestUseCase` и определяют,
запускать ли перегенерацию. Тесты фиксируют поведение после выноса в
`domain/services/checker_policy.py`.
"""

from src.domain.services.checker_policy import (
    blocking_issues,
    checker_found_issues,
    explicit_severity,
    has_blocking_issues,
    is_soft_nonblocking_issue,
    issue_text,
    merge_checker_results,
)


def _issues_result(*issues):
    return {"status": "issues_found", "summary": "test", "issues": list(issues)}


class TestExplicitSeverity:
    def test_blocking_severity_wins_over_soft_markers(self):
        issue = {"severity": "blocking", "type": "coverage_gap", "description": "недостаточное покрытие"}
        assert explicit_severity(issue) is True
        assert is_soft_nonblocking_issue(issue) is False

    def test_soft_severity_wins_over_blocking_markers(self):
        issue = {"severity": "soft", "description": "неверный endpoint /api/v1/none"}
        assert explicit_severity(issue) is False
        assert is_soft_nonblocking_issue(issue) is True

    def test_unknown_severity_falls_back_to_markers(self):
        assert explicit_severity({"severity": "whatever"}) is None
        assert explicit_severity({}) is None
        assert explicit_severity({"severity": "   "}) is None

    def test_russian_severity_labels(self):
        assert explicit_severity({"severity": "Блокирующая"}) is True
        assert explicit_severity({"severity": "мягкая"}) is False


class TestMarkerFallback:
    def test_soft_issue_type_is_nonblocking(self):
        assert is_soft_nonblocking_issue({"type": "coverage_gap", "description": "мало кейсов"}) is True

    def test_soft_issue_type_with_blocking_marker_stays_blocking(self):
        issue = {"type": "coverage_gap", "description": "отсутствует обязательное поле email"}
        assert is_soft_nonblocking_issue(issue) is False

    def test_soft_marker_in_text_is_nonblocking(self):
        assert is_soft_nonblocking_issue({"type": "other", "description": "недостаточное покрытие негативных кейсов"}) is True

    def test_unknown_issue_without_markers_is_blocking(self):
        # Умолчание консервативное: непонятное замечание считается блокирующим.
        assert is_soft_nonblocking_issue({"type": "other", "description": "что-то пошло не так"}) is False

    def test_markers_are_case_insensitive(self):
        assert is_soft_nonblocking_issue({"type": "other", "description": "COVERAGE gap"}) is True

    def test_marker_matched_across_all_text_fields(self):
        issue = {"type": "x", "description": "", "generated_reference": "placeholder {{id}}"}
        assert "placeholder" in issue_text(issue)
        assert is_soft_nonblocking_issue(issue) is False


class TestBlockingIssues:
    def test_ok_status_yields_nothing(self):
        assert blocking_issues({"status": "ok", "issues": [{"type": "x"}]}) == []
        assert has_blocking_issues({"status": "ok", "issues": []}) is False

    def test_non_dict_result_yields_nothing(self):
        assert blocking_issues("не JSON") == []
        assert blocking_issues(None) == []
        assert checker_found_issues("не JSON") is False

    def test_non_list_issues_yields_nothing(self):
        assert blocking_issues({"status": "issues_found", "issues": "oops"}) == []

    def test_non_dict_entries_are_skipped(self):
        result = _issues_result("строка", {"severity": "blocking", "description": "x"})
        assert len(blocking_issues(result)) == 1

    def test_only_blocking_are_returned(self):
        result = _issues_result(
            {"type": "coverage_gap", "description": "мало негативных кейсов"},
            {"type": "contract", "description": "endpoint не найден"},
        )
        blocking = blocking_issues(result)
        assert len(blocking) == 1
        assert blocking[0]["type"] == "contract"
        assert has_blocking_issues(result) is True


class TestMergeCheckerResults:
    def test_merges_issues_and_summaries(self):
        merged = merge_checker_results(
            {"status": "issues_found", "summary": "контракт", "issues": [{"type": "a"}]},
            {"status": "issues_found", "summary": "llm", "issues": [{"type": "b"}]},
        )
        assert merged["status"] == "issues_found"
        assert [issue["type"] for issue in merged["issues"]] == ["a", "b"]
        assert merged["summary"] == "контракт | llm"

    def test_empty_inputs_produce_ok(self):
        merged = merge_checker_results({"status": "ok", "issues": []}, None, "мусор")
        assert merged["status"] == "ok"
        assert merged["issues"] == []

    def test_non_dict_llm_result_does_not_break_merge(self):
        # Correct-checker возвращает сырой ответ модели, если он не распарсился.
        merged = merge_checker_results(
            {"status": "issues_found", "summary": "контракт", "issues": [{"type": "a"}]},
            "необработанный ответ модели",
        )
        assert len(merged["issues"]) == 1
