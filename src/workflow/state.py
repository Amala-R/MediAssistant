from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime

from configs.constants import WorkflowState as WorkflowStateEnum, QueryType, CaveatType

class MedicalWorkflowState(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True, validate_assignment=True)
    # Core workflow tracking
    current_state: WorkflowStateEnum = Field(default=WorkflowStateEnum.INITIALIZED)
    query_id: str = Field(..., description="Unique identifier for this query")
    patient_id: Optional[str] = Field(None, description="Patient identifier if available")
    
    # Input data
    original_query: str = Field(..., description="Original user query")
    processed_query: Optional[str] = Field(None, description="Processed/cleaned query")
    query_type: Optional[QueryType] = Field(None, description="Classified query type")
    medical_specialty: Optional[str] = Field(None, description="Identified medical specialty")
    
    # Retrieval results
    retrieved_documents: List[Dict[str, Any]] = Field(default_factory=list)
    document_scores: List[float] = Field(default_factory=list)
    total_documents_found: int = Field(default=0)
    
    # LLM processing
    llm_response: Optional[str] = Field(None, description="Generated response from LLM")
    confidence_score: float = Field(default=0.0, ge=0.0, le=1.0)
    reasoning_steps: List[str] = Field(default_factory=list)
    
    # Caveat system
    caveats: List[Dict[str, Any]] = Field(default_factory=list)
    caveat_flags: List[CaveatType] = Field(default_factory=list)
    requires_human_review: bool = Field(default=False)
    
    # Final output
    final_response: Optional[str] = Field(None, description="Final formatted response")
    sources_cited: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    
    # Metadata
    processing_start_time: datetime = Field(default_factory=datetime.now)
    processing_end_time: Optional[datetime] = Field(None)
    total_processing_time: Optional[float] = Field(None)
    model_used: Optional[str] = Field(None)
    
    # Patient Context Data
    patient_history: Optional[List[Dict[str, Any]]] = Field(None, description="Patient medical history")
    patient_medications: Optional[List[Dict[str, Any]]] = Field(None, description="Current patient medications")
    patient_conditions: Optional[List[Dict[str, Any]]] = Field(None, description="Patient medical conditions")
    patient_risk_factors: Optional[Dict[str, Any]] = Field(None, description="Patient risk factor analysis")
    
    # Diagnosis Assistance
    requires_diagnosis_assistance: bool = Field(default=False)
    differential_diagnosis_context: Optional[Dict[str, Any]] = Field(None)
    diagnosis_assistance: Optional[Dict[str, Any]] = Field(None)
    differential_diagnoses: Optional[List[Dict[str, Any]]] = Field(None)
    diagnosis_probabilities: Optional[List[Dict[str, Any]]] = Field(None)
    red_flags: Optional[List[Dict[str, Any]]] = Field(None)
    diagnostic_recommendations: Optional[List[Dict[str, Any]]] = Field(None)
    
    # Treatment Recommendations
    requires_treatment_recommendations: bool = Field(default=False)
    treatment_context: Optional[Dict[str, Any]] = Field(None)
    treatment_recommendations: Optional[Dict[str, Any]] = Field(None)
    recommended_treatments: Optional[List[Dict[str, Any]]] = Field(None)
    treatment_safety_analysis: Optional[Dict[str, Any]] = Field(None)
    treatment_effectiveness_predictions: Optional[Dict[str, Any]] = Field(None)
    
    # Medication Analysis
    requires_medication_analysis: bool = Field(default=False)
    medication_context: Optional[Dict[str, Any]] = Field(None)
    medication_guidance: Optional[Dict[str, Any]] = Field(None)
    
    # Enhanced Retrieval Data
    retrieval_sources: Optional[Dict[str, int]] = Field(None, description="Count of sources by type")
    evidence_quality: Optional[Dict[str, Any]] = Field(None, description="Quality assessment of evidence")

    # Error handling
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    
    # Routing decisions
    next_node: Optional[str] = Field(None, description="Next node to execute")
    should_continue: bool = Field(default=True)
    max_iterations: int = Field(default=5)
    current_iteration: int = Field(default=0)

    def add_error(self, error: str):
        self.errors.append(error)
        
    def add_warning(self, warning: str):
        self.warnings.append(warning)
        
    def add_caveat(self, caveat_type: CaveatType, description: str, severity: str = "medium"):
        self.caveats.append({
            "type": caveat_type.value,
            "description": description,
            "severity": severity,
            "timestamp": datetime.now().isoformat()
        })
        self.caveat_flags.append(caveat_type)
        
    def set_final_response(self, response: str):
        self.final_response = response
        self.processing_end_time = datetime.now()
        if self.processing_start_time:
            self.total_processing_time = (self.processing_end_time - self.processing_start_time).total_seconds()
            
    def increment_iteration(self):
        self.current_iteration += 1
        if self.current_iteration >= self.max_iterations:
            self.should_continue = False
            self.add_warning("Maximum iterations reached")
            
    def has_errors(self) -> bool:
        return len(self.errors) > 0
        
    def needs_human_review(self) -> bool:
        return (
            self.requires_human_review or
            self.confidence_score < 0.5 or
            CaveatType.CONTRADICTORY_SOURCES in self.caveat_flags or
            len(self.errors) > 0
        ) 