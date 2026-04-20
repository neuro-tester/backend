from schemas import SuccessResponse, JSONAgentData, JSONAgentStructured

def build_test_response(created_test: dict, test_content, test_name: str) -> SuccessResponse[JSONAgentData]:
    if isinstance(test_content, dict):
        structured_test = JSONAgentStructured.model_validate(test_content)
    else:
        structured_test = test_content  

    data = JSONAgentData(
        test_id=created_test["_id"],
        test_name=test_name,
        test=structured_test
    )
    return SuccessResponse(success=True, data=data)