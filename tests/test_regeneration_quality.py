import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from src.application.common.exceptions import GenerationError
from src.application.dto.generation import GenerateTestCommand, RetryPolicy
from src.application.use_cases.regenerate_test import RegenerateTestFromResultsUseCase
from src.domain.entities.tests import TestType as TType
from src.domain.services.openapi_index import build_index


@pytest.mark.asyncio
@pytest.mark.parametrize("generated", [{"scenarios": []}, {"scenarios": [{"steps": [{"method": "INVALID", "endpoint": "/invented"}]}]}])
async def test_invalid_improvement_never_overwrites_saved_test(generated):
    saved = SimpleNamespace(test_id="saved", test_name="original", test_type=TType.E2E,
                            test={"scenarios": [{"scenario_name": "original", "steps": []}]})
    repo = SimpleNamespace(get=AsyncMock(return_value=saved), update=AsyncMock(), create=AsyncMock())
    pipeline = SimpleNamespace(
        build_spec_context=AsyncMock(return_value=SimpleNamespace(index=build_index([json.dumps({"openapi": "3.0.0", "paths": {"/users": {"get": {"responses": {"200": {"description": "ok"}}}}}})]))),
        plan=AsyncMock(), generate=AsyncMock(return_value=generated),
    )
    use_case = RegenerateTestFromResultsUseCase(repo, pipeline, None, retry_policy=RetryPolicy(enabled=False))
    use_case._analysis_prompt = AsyncMock(return_value="fix")
    with pytest.raises(GenerationError):
        await use_case.execute(GenerateTestCommand(1, "test"), test_id_for_analysis="saved")
    repo.update.assert_not_awaited()
    repo.create.assert_not_awaited()
    assert saved.test["scenarios"][0]["scenario_name"] == "original"
