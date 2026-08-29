import pytest

from src.config import Config


def _config(**overrides) -> Config:
    return Config(_env_file=None, SECRET_KEY="test-secret", TIMEWEB_API_KEY="test-key", **overrides)


class TestRequiredSecrets:
    def test_placeholder_secret_key_is_rejected(self) -> None:
        config = Config(_env_file=None, TIMEWEB_API_KEY="test-key")

        with pytest.raises(ValueError, match="SECRET_KEY"):
            config.validate_required_secrets()

    def test_placeholder_timeweb_key_is_rejected_for_timeweb_provider(self) -> None:
        config = Config(_env_file=None, SECRET_KEY="test-secret", AGENT_LLM_PROVIDER="timeweb")

        with pytest.raises(ValueError, match="TIMEWEB_API_KEY"):
            config.validate_required_secrets()

    def test_timeweb_key_is_not_required_for_ollama_provider(self) -> None:
        config = Config(_env_file=None, SECRET_KEY="test-secret", AGENT_LLM_PROVIDER="ollama")

        config.validate_required_secrets()

    def test_configured_secrets_pass(self) -> None:
        _config().validate_required_secrets()

    def test_blank_secret_is_treated_as_missing(self) -> None:
        config = Config(_env_file=None, SECRET_KEY="   ", TIMEWEB_API_KEY="test-key")

        with pytest.raises(ValueError, match="SECRET_KEY"):
            config.validate_required_secrets()


class TestRateLimitPolicies:
    def test_expensive_policies_are_not_fail_open_by_default(self) -> None:
        fail_open = _config().fail_open_rate_limit_policies()

        assert "generation" not in fail_open
        assert "executor" not in fail_open

    def test_cheap_policies_stay_fail_open_by_default(self) -> None:
        fail_open = _config().fail_open_rate_limit_policies()

        assert {"default", "auth"} <= fail_open

    def test_policies_can_be_overridden(self) -> None:
        config = _config(RATE_LIMIT_FAIL_OPEN_POLICIES="default, generation ")

        assert config.fail_open_rate_limit_policies() == {"default", "generation"}


class TestTrustedProxies:
    def test_empty_list_keeps_previous_behaviour(self) -> None:
        assert _config().trusted_proxy_ips() == frozenset()

    def test_list_is_parsed(self) -> None:
        config = _config(TRUSTED_PROXY_IPS="10.0.0.1, 10.0.0.2 ,")

        assert config.trusted_proxy_ips() == {"10.0.0.1", "10.0.0.2"}


class TestCorsDefaults:
    def test_origin_regex_is_disabled_by_default(self) -> None:
        assert _config().CORS_ALLOW_ORIGIN_REGEX is None

    def test_origin_check_is_enabled_by_default(self) -> None:
        assert _config().CSRF_ENFORCE_ORIGIN is True


class TestExecutorDefaults:
    def test_redirects_are_disabled_by_default(self) -> None:
        assert _config().EXECUTOR_FOLLOW_REDIRECTS is False

    def test_revalidation_is_enabled_by_default(self) -> None:
        assert _config().EXECUTOR_REVALIDATE_EACH_REQUEST is True

    def test_infra_logs_do_not_default_to_debug(self) -> None:
        assert _config().INFRA_LOG_LEVEL == "INFO"
