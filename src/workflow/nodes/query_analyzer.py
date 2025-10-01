import re
from typing import Dict, Any

from src.workflow.state import MedicalWorkflowState
from src.tools.medical_tools import (
    validate_medical_query_tool,
    clean_medical_query_tool,
    classify_medical_query_tool,
    identify_medical_specialty_tool
)
from configs.constants import QueryType, WorkflowState as WorkflowStateEnum

class QueryAnalyzerNode:
    def execute(self, state: MedicalWorkflowState) -> MedicalWorkflowState:
        try:
            processed_query = self.process_query(state.original_query)
            validation_result = self.validate_query(processed_query)
            
            if not validation_result["is_valid"]:
                state.add_error(validation_result["error"])
                state.should_continue = False
                return state
            
            self.classify_and_analyze_query(state, processed_query)
            self.update_workflow_state(state)
            return state
            
        except Exception as e:
            print(f"Query analyzer error: {str(e)}")
            import traceback
            traceback.print_exc()
            state.add_error(f"Query analysis failed: {str(e)}")
            state.should_continue = False
            return state
    
    def process_query(self, original_query: str) -> str:
        return clean_medical_query_tool.invoke({"query": original_query})
    
    def validate_query(self, processed_query: str) -> dict:
        return validate_medical_query_tool.invoke({"query": processed_query})
    
    def classify_and_analyze_query(self, state: MedicalWorkflowState, processed_query: str):
        state.processed_query = processed_query
        query_type_str = classify_medical_query_tool.invoke({"query": processed_query})
        state.query_type = QueryType(query_type_str)
        specialty = identify_medical_specialty_tool.invoke({"query": processed_query})
        state.medical_specialty = specialty
    
    def update_workflow_state(self, state: MedicalWorkflowState):
        state.current_state = WorkflowStateEnum.QUERY_ANALYZED
        state.next_node = "retrieval"
    
    def get_node_name(self) -> str:
        return "query_analyzer" 