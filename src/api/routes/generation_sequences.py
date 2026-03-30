from fastapi import APIRouter, Depends

router = APIRouter(
    prefix="/generation-sequences",
    tags=["Последовательности генераций"],
)

@router.post("/units")
async def generate_units_sequence():
    ...


@router.post("/integrations")
async def generate_integrations_sequence():
    ...


@router.post("/end-to-end")
async def generate_e2e_sequence():
    ...