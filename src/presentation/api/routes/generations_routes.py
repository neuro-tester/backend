import logging

from fastapi import Depends

from src.presentation.api.middlewares.routing_middleware import Router
from src.application.use_cases.generate_test import GenerateE2ETestUseCase
from src.presentation.api.dependencies import get_current_user, get_generate_e2e_test_use_case
from src.presentation.schemas.api_schemas.neuro_schemas import PromptSchema, JSONAgentData
from src.application.dto.generation import GenerateE2ETestCommand
from src.application.dto.neuro import JSONAgentStructured

logger = logging.getLogger(__name__)

router = Router(
    prefix="/generation-sequences",
    tags=["Последовательности генераций"],
)


@router.post("/units")
async def generate_units_sequence():
    return {"Hello": "world"}


@router.post("/integrations")
async def generate_integrations_sequence():
    return {"Hello": "world"}


@router.post("/end-to-end", response_model=JSONAgentData)
async def generate_e2e_sequence(
        prompt: PromptSchema,
        current_user=Depends(get_current_user),
        use_case: GenerateE2ETestUseCase = Depends(get_generate_e2e_test_use_case),
):
    generated = await use_case.execute(
        GenerateE2ETestCommand(
            user_id=current_user.id,
            prompt=prompt.text,
        )
    )
    return JSONAgentData(
        test_id=generated.test_id,
        test_name=generated.test_name,
        test=JSONAgentStructured(**generated.test),
    )
