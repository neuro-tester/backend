from pydantic import BaseModel, Field
from typing import List, Optional, Literal

class FailedScenario(BaseModel):
    """Модель конкретного проваленного сценария для описания анализа тестирования"""
    scenario_id: str
    endpoint: str
    method: str
    status_code: Optional[str] = None
    error_message: str
    presumed_cause: str
    error_type: Literal["GENERATION_ISSUE", "API_LOGIC_ISSUE", "INFRA_ISSUE", "UNKNOWN"]

class TestAnalysis(BaseModel):
    """Модель для описания анализа тестирования"""
    overall_success_rate: float
    passed_count: int
    failed_count: int
    total_scenarios: int
    
    error_classification: Literal["GENERATION_ISSUE", "API_LOGIC_ISSUE", "INFRA_ISSUE", "MIXED", "UNKNOWN", "NO_ERROR"] = "UNKNOWN"
    
    summary: str
    detailed_analysis: str
    
    failed_scenarios: List[FailedScenario]
    
    is_generation_problem: bool
    regeneration_needed: bool
    regeneration_prompt: Optional[str] = None
    
    possible_root_causes: List[str]
    recommendations: List[str]
    confidence: float