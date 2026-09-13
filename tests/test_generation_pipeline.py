"""Агентная часть генерации: веер по потокам против одного вызова.

Веер - главный рычаг по количеству сценариев: раньше N расширенных потоков
склеивались в одну строку и уходили одним запросом, где модель сжимала их под
общий лимит токенов.
"""

import asyncio

import pytest
from src.application.common.exceptions import GenerationError, EmptyGenerationError

from src.application.use_cases.generation_pipeline import (
    FLOW_SEPARATOR,
    GenerationPipeline,
    GenerationPlan,
)
from src.domain.entities.tests import TestType as TType


class FakeScenarioAgent:
    """Считает вызовы и возвращает по одному сценарию на вызов."""

    def __init__(self, fail_on: set[str] | None = None):
        self.calls: list[str] = []
        self.max_parallel = 0
        self._active = 0
        self.fail_on = fail_on or set()

    async def generate(self, flow_text, spec_context, regeneration_prompt=None, type_instructions=""):
        self._active += 1
        self.max_parallel = max(self.max_parallel, self._active)
        try:
            await asyncio.sleep(0)
            self.calls.append(flow_text)
            if flow_text in self.fail_on:
                raise RuntimeError("модель не ответила")
            return f"scenario({flow_text})"
        finally:
            self._active -= 1


class FakeJsonAgent:
    def __init__(self):
        self.received: list[str] = []
        self.received_types: list[object] = []

    async def generate(self, scenario_text, test_type=None):
        self.received.append(scenario_text)
        self.received_types.append(test_type)
        return {"scenarios": [{"scenario_name": "s", "steps": []}]}


def _pipeline(scenario_agent, json_agent=None, **kwargs) -> GenerationPipeline:
    return GenerationPipeline(
        files=None,
        prompt_generator=None,
        flow_generator=None,
        scenario_generator=scenario_agent,
        json_generator=json_agent or FakeJsonAgent(),
        **kwargs,
    )


def _plan(*flows: str) -> GenerationPlan:
    return GenerationPlan(prompt_result="planned", flows=list(flows))


class TestFanout:
    @pytest.mark.asyncio
    async def test_each_flow_gets_its_own_call(self):
        agent = FakeScenarioAgent()
        pipeline = _pipeline(agent, fanout_enabled=True)

        await pipeline.scenario_text(_plan("f1", "f2", "f3"), None, TType.UNIT)

        assert agent.calls == ["f1", "f2", "f3"]

    @pytest.mark.asyncio
    async def test_results_are_merged(self):
        pipeline = _pipeline(FakeScenarioAgent(), fanout_enabled=True)

        text = await pipeline.scenario_text(_plan("f1", "f2"), None, TType.UNIT)

        assert text == FLOW_SEPARATOR.join(["scenario(f1)", "scenario(f2)"])

    @pytest.mark.asyncio
    async def test_concurrency_is_capped(self):
        agent = FakeScenarioAgent()
        pipeline = _pipeline(agent, fanout_enabled=True, scenario_concurrency=2)

        await pipeline.scenario_text(_plan("f1", "f2", "f3", "f4", "f5"), None, TType.E2E)

        assert agent.max_parallel <= 2

    @pytest.mark.asyncio
    async def test_failed_flow_is_retried_and_incomplete_result_is_rejected(self):
        agent = FakeScenarioAgent(fail_on={"f2"})
        pipeline = _pipeline(agent, fanout_enabled=True)

        with pytest.raises(GenerationError):
            await pipeline.scenario_text(_plan("f1", "f2", "f3"), None, TType.E2E)
        assert agent.calls.count("f2") == 2
        assert agent.calls.count("f1") == 1

    @pytest.mark.asyncio
    async def test_all_flows_failing_raises_error(self):
        agent = FakeScenarioAgent(fail_on={"f1", "f2"})
        pipeline = _pipeline(agent, fanout_enabled=True)

        with pytest.raises(GenerationError):
            await pipeline.scenario_text(_plan("f1", "f2"), None, TType.E2E)

    @pytest.mark.asyncio
    async def test_zero_concurrency_is_clamped_to_one(self):
        agent = FakeScenarioAgent()
        pipeline = _pipeline(agent, fanout_enabled=True, scenario_concurrency=0)

        await pipeline.scenario_text(_plan("f1", "f2"), None, TType.UNIT)

        assert agent.max_parallel == 1


class TestSingleCall:
    @pytest.mark.asyncio
    async def test_disabled_fanout_joins_flows_into_one_call(self):
        agent = FakeScenarioAgent()
        pipeline = _pipeline(agent, fanout_enabled=False)

        await pipeline.scenario_text(_plan("f1", "f2"), None, TType.E2E)

        assert agent.calls == [FLOW_SEPARATOR.join(["f1", "f2"])]

    @pytest.mark.asyncio
    async def test_single_flow_never_fans_out(self):
        agent = FakeScenarioAgent()
        pipeline = _pipeline(agent, fanout_enabled=True)

        await pipeline.scenario_text(_plan("only"), None, TType.UNIT)

        assert agent.calls == ["only"]


class TestToTest:
    @pytest.mark.asyncio
    async def test_test_type_reaches_json_agent(self):
        json_agent = FakeJsonAgent()
        pipeline = _pipeline(FakeScenarioAgent(), json_agent)

        await pipeline.to_test("text", test_type=TType.INTEGRATION)

        assert json_agent.received_types == [TType.INTEGRATION]

    @pytest.mark.asyncio
    async def test_generated_test_is_normalized(self):
        pipeline = _pipeline(FakeScenarioAgent())

        result = await pipeline.to_test("text", test_type=TType.UNIT)

        assert "scenarios" in result


@pytest.mark.asyncio
async def test_json_conversion_preserves_each_flow():
    json_agent = FakeJsonAgent()
    pipeline = _pipeline(FakeScenarioAgent(), json_agent)
    result = await pipeline.generate(_plan("first", "second", "third"), None, TType.E2E)
    assert json_agent.received == ["scenario(first)", "scenario(second)", "scenario(third)"]
    assert len(result["scenarios"]) == 3


@pytest.mark.asyncio
async def test_empty_text_does_not_reach_json_agent():
    json_agent = FakeJsonAgent()
    pipeline = _pipeline(FakeScenarioAgent(), json_agent)
    with pytest.raises(EmptyGenerationError):
        await pipeline.to_test("   ", TType.UNIT)
    assert not json_agent.received


@pytest.mark.asyncio
async def test_transient_failure_retries_only_failed_flow():
    class TransientAgent(FakeScenarioAgent):
        async def generate(self, flow_text, *args, **kwargs):
            if flow_text == "retry" and not self.calls.count(flow_text):
                self.calls.append(flow_text)
                raise RuntimeError("temporary")
            return await super().generate(flow_text, *args, **kwargs)
    agent = TransientAgent()
    text = await _pipeline(agent).scenario_text(_plan("ok", "retry"), None, TType.E2E)
    assert "scenario(retry)" in text
    assert agent.calls.count("ok") == 1
    assert agent.calls.count("retry") == 2
