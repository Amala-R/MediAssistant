from typing import Dict, Any
from langgraph.graph import StateGraph, END

from src.workflow.state import MedicalWorkflowState
from src.workflow.nodes.query_analyzer import QueryAnalyzerNode
from src.workflow.nodes.patient_context_node import PatientContextNode
from src.workflow.nodes.multi_source_retrieval import MultiSourceRetrievalNode
from src.workflow.nodes.diagnosis_assistant_node import DiagnosisAssistantNode
from src.workflow.nodes.treatment_recommender_node import TreatmentRecommenderNode
from src.workflow.nodes.llm_generator import LLMGeneratorNode
from src.workflow.nodes.caveat_checker import CaveatCheckerNode
from src.workflow.nodes.output_formatter import OutputFormatterNode
from src.config.config import Config
from src.db.database_manager import DatabaseManager
from src.tools.medical_tools import (
    validate_medical_query_tool,
    clean_medical_query_tool,
    classify_medical_query_tool,
    identify_medical_specialty_tool,
    search_pubmed_tool,
    search_clinical_trials_tool,
    search_drug_database_tool,
    search_clinical_guidelines_tool,
    search_treatment_protocols_tool,
    search_symptom_checker_tool,
    search_vector_store_tool,
    generate_embeddings_tool,
    store_medical_document_tool,
    generate_medical_response_tool,
    calculate_confidence_score_tool,
    check_contradictory_sources_tool,
    check_outdated_sources_tool,
    retrieve_patient_history_tool,
    retrieve_patient_medications_tool,
    retrieve_patient_conditions_tool,
    analyze_patient_risk_factors_tool,
    generate_differential_diagnosis_tool,
    calculate_diagnosis_probability_tool,
    identify_red_flags_tool,
    suggest_diagnostic_tests_tool,
    generate_treatment_recommendations_tool,
    check_treatment_contraindications_tool,
    analyze_treatment_effectiveness_tool,
    suggest_medication_adjustments_tool
)

class MedicalWorkflow:
    def __init__(self):
        self.config = Config()
        self.db_manager = DatabaseManager()
        self.initialize_workflow_nodes()
        self.register_medical_tools()
        self.workflow = self.build_workflow()
        
    def initialize_workflow_nodes(self):
        self.query_analyzer = QueryAnalyzerNode()
        self.patient_context_node = PatientContextNode()
        self.multi_source_retrieval_node = MultiSourceRetrievalNode()
        self.diagnosis_assistant_node = DiagnosisAssistantNode()
        self.treatment_recommender_node = TreatmentRecommenderNode()
        self.llm_generator = LLMGeneratorNode()
        self.caveat_checker = CaveatCheckerNode()
        self.output_formatter = OutputFormatterNode()
    
    def register_medical_tools(self):
        self.medical_tools = [
            validate_medical_query_tool,
            clean_medical_query_tool,
            classify_medical_query_tool,
            identify_medical_specialty_tool,
            search_pubmed_tool,
            search_clinical_trials_tool,
            search_drug_database_tool,
            search_clinical_guidelines_tool,
            search_treatment_protocols_tool,
            search_symptom_checker_tool,
            search_vector_store_tool,
            generate_embeddings_tool,
            store_medical_document_tool,
            generate_medical_response_tool,
            calculate_confidence_score_tool,
            check_contradictory_sources_tool,
            check_outdated_sources_tool,
            retrieve_patient_history_tool,
            retrieve_patient_medications_tool,
            retrieve_patient_conditions_tool,
            analyze_patient_risk_factors_tool,
            generate_differential_diagnosis_tool,
            calculate_diagnosis_probability_tool,
            identify_red_flags_tool,
            suggest_diagnostic_tests_tool,
            generate_treatment_recommendations_tool,
            check_treatment_contraindications_tool,
            analyze_treatment_effectiveness_tool,
            suggest_medication_adjustments_tool
        ]
        
    def build_workflow(self) -> StateGraph:
        workflow = StateGraph(MedicalWorkflowState)
        
        self.add_workflow_nodes(workflow)
        self.set_workflow_entry_point(workflow)
        self.add_workflow_edges(workflow)
        
        return workflow
    
    def add_workflow_nodes(self, workflow: StateGraph):
        workflow.add_node("query_analyzer", self.execute_query_analyzer)
        workflow.add_node("patient_context", self.execute_patient_context)
        workflow.add_node("multi_source_retrieval", self.execute_multi_source_retrieval)
        workflow.add_node("diagnosis_assistant", self.execute_diagnosis_assistant)
        workflow.add_node("treatment_recommender", self.execute_treatment_recommender)
        workflow.add_node("llm_generator", self.execute_llm_generator)
        workflow.add_node("caveat_checker", self.execute_caveat_checker)
        workflow.add_node("output_formatter", self.execute_output_formatter)
    
    def set_workflow_entry_point(self, workflow: StateGraph):
        workflow.set_entry_point("query_analyzer")
    
    def add_workflow_edges(self, workflow: StateGraph):
        workflow.add_edge("query_analyzer", "patient_context")
        
        workflow.add_conditional_edges(
            "patient_context",
            self.route_after_patient_context,
            {
                "multi_source_retrieval": "multi_source_retrieval",
                "end": END
            }
        )
        
        workflow.add_conditional_edges(
            "multi_source_retrieval",
            self.route_after_retrieval,
            {
                "diagnosis_assistant": "diagnosis_assistant",
                "treatment_recommender": "treatment_recommender",
                "llm_generator": "llm_generator",
                "end": END
            }
        )
        
        workflow.add_edge("diagnosis_assistant", "llm_generator")
        workflow.add_edge("treatment_recommender", "llm_generator")
        
        # Add the missing edges for the rest of the workflow
        self.add_llm_generator_edges(workflow)
        self.add_caveat_checker_edges(workflow)
        self.add_output_formatter_edges(workflow)
    
    def add_llm_generator_edges(self, workflow: StateGraph):
        workflow.add_conditional_edges(
            "llm_generator",
            self.route_after_llm_generation,
            {"caveat_checker": "caveat_checker", "output_formatter": "output_formatter", "end": END}
        )
    
    def add_caveat_checker_edges(self, workflow: StateGraph):
        workflow.add_conditional_edges(
            "caveat_checker",
            self.route_after_caveat_check,
            {"output_formatter": "output_formatter", "end": END}
        )
    
    def add_output_formatter_edges(self, workflow: StateGraph):
        workflow.add_edge("output_formatter", END)
    
    def execute_query_analyzer(self, state: MedicalWorkflowState) -> MedicalWorkflowState:
        return self.query_analyzer.execute(state)
    
    def execute_patient_context(self, state: MedicalWorkflowState) -> MedicalWorkflowState:
        return self.patient_context_node.execute(state)
    
    def execute_multi_source_retrieval(self, state: MedicalWorkflowState) -> MedicalWorkflowState:
        return self.multi_source_retrieval_node.execute(state)
    
    def execute_diagnosis_assistant(self, state: MedicalWorkflowState) -> MedicalWorkflowState:
        return self.diagnosis_assistant_node.execute(state)
    
    def execute_treatment_recommender(self, state: MedicalWorkflowState) -> MedicalWorkflowState:
        return self.treatment_recommender_node.execute(state)
    
    def execute_llm_generator(self, state: MedicalWorkflowState) -> MedicalWorkflowState:
        return self.llm_generator.execute(state)
    
    def execute_caveat_checker(self, state: MedicalWorkflowState) -> MedicalWorkflowState:
        return self.caveat_checker.execute(state)
    
    def execute_output_formatter(self, state: MedicalWorkflowState) -> MedicalWorkflowState:
        return self.output_formatter.execute(state)
    
    def route_after_patient_context(self, state: MedicalWorkflowState) -> str:
        if state.has_errors() or not state.should_continue:
            return "end"
        return "multi_source_retrieval"
    
    def route_after_retrieval(self, state: MedicalWorkflowState) -> str:
        print(f"Routing after retrieval - has_errors: {state.has_errors()}, should_continue: {state.should_continue}")
        if state.has_errors() or not state.should_continue:
            return "end"
        
        requires_diagnosis = hasattr(state, 'requires_diagnosis_assistance') and state.requires_diagnosis_assistance
        requires_treatment = hasattr(state, 'requires_treatment_recommendations') and state.requires_treatment_recommendations
        print(f"Requires diagnosis: {requires_diagnosis}, requires treatment: {requires_treatment}")
        
        if requires_diagnosis:
            return "diagnosis_assistant"
        elif requires_treatment:
            return "treatment_recommender"
        else:
            return "llm_generator"
    
    def route_after_llm_generation(self, state: MedicalWorkflowState) -> str:
        if state.llm_response and len(state.llm_response) > 0:
            if state.has_errors():
                state.errors = []
            if not state.should_continue:
                state.should_continue = True
        
        if state.has_errors() or not state.should_continue:
            return "end"
        
        enable_caveats = self.config.get('workflow', {}).get('enable_caveats', False)
        if enable_caveats:
            return "caveat_checker"
        else:
            return "output_formatter"
    
    def route_after_caveat_check(self, state: MedicalWorkflowState) -> str:
        if state.has_errors() or not state.should_continue:
            return "end"
        return "output_formatter"
    
    def run(self, query: str, patient_id: str = None) -> Dict[str, Any]:
        try:
            initial_state = self.create_initial_state(query, patient_id)
            self.store_medical_query(initial_state)
            final_state = self.execute_workflow_with_tools(initial_state)
            self.store_query_response(final_state)
            return self.format_workflow_results(final_state)
        except Exception as e:
            print(f"Workflow execution error: {str(e)}")
            import traceback
            traceback.print_exc()
            return self.create_error_response(str(e))
    
    def create_initial_state(self, query: str, patient_id: str = None) -> MedicalWorkflowState:
        query_id = self.db_manager.generate_id()
        return MedicalWorkflowState(
            query_id=query_id,
            patient_id=patient_id,
            original_query=query
        )
    
    def store_medical_query(self, state: MedicalWorkflowState):
        from src.db.models import MedicalQuery
        medical_query = MedicalQuery(
            query_id=state.query_id,
            patient_id=state.patient_id,
            query_text=state.original_query
        )
        self.db_manager.store_medical_query(medical_query)
    
    def execute_workflow_with_tools(self, initial_state: MedicalWorkflowState) -> MedicalWorkflowState:
        compiled_workflow = self.workflow.compile()
        final_state = None
        for state in compiled_workflow.stream(initial_state):
            final_state = state
        return self.extract_final_state(final_state)
    
    def extract_final_state(self, final_state):
        if isinstance(final_state, dict):
            # Extract the state from the dictionary (LangGraph returns dict with node names as keys)
            state_value = list(final_state.values())[-1]
            
            if isinstance(state_value, MedicalWorkflowState):
                return state_value
            elif isinstance(state_value, dict):
                # LangGraph with Pydantic models serializes state to dict
                # We need to reconstruct the MedicalWorkflowState from the dict
                try:
                    reconstructed_state = MedicalWorkflowState(**state_value)
                    return reconstructed_state
                except Exception as e:
                    print(f"Error reconstructing state from dict: {e}")
                    error_state = MedicalWorkflowState(
                        query_id="error",
                        original_query="Error in workflow execution"
                    )
                    error_state.add_error(f"Failed to reconstruct state from dict: {str(e)}")
                    return error_state
            else:
                # If we get an unexpected type, create an error state
                error_state = MedicalWorkflowState(
                    query_id="error",
                    original_query="Error in workflow execution"
                )
                error_state.add_error(f"Unexpected state type: {type(state_value)}")
                return error_state
        elif isinstance(final_state, MedicalWorkflowState):
            return final_state
        else:
            # Handle case where final_state is None or unexpected type
            error_state = MedicalWorkflowState(
                query_id="error",
                original_query="Error in workflow execution"
            )
            error_state.add_error(f"No valid final state returned. Got: {type(final_state)}")
            return error_state
    
    def store_query_response(self, final_state: MedicalWorkflowState):
        try:
            if hasattr(final_state, 'final_response') and final_state.final_response:
                response = self.create_query_response_model(final_state)
                response_id = self.db_manager.store_query_response(response)
                
                # Also create medical history record if patient_id exists
                if final_state.patient_id:
                    self.store_medical_history(final_state, response_id)
        except Exception as e:
            print(f"Warning: Failed to store query response: {str(e)}")
            # Continue execution even if storage fails
    
    def store_medical_history(self, state: MedicalWorkflowState, response_id: str):
        """Create a medical history record linking patient, query, and response"""
        try:
            from src.db.models import MedicalHistory
            history = MedicalHistory(
                history_id=self.db_manager.generate_id(),
                patient_id=state.patient_id,
                query_id=state.query_id,
                response_id=response_id,
                interaction_type="consultation"
            )
            self.db_manager.store_medical_history(history)
        except Exception as e:
            print(f"Warning: Failed to store medical history: {str(e)}")
    
    def create_query_response_model(self, state: MedicalWorkflowState):
        from src.db.models import QueryResponse
        return QueryResponse(
            response_id=self.db_manager.generate_id(),
            query_id=state.query_id,
            response_text=state.final_response,
            confidence_score=state.confidence_score,
            sources_used=state.sources_cited,
            caveats=[caveat['description'] for caveat in state.caveats],
            processing_time=state.total_processing_time,
            model_used=state.model_used or "unknown"
        )
    
    def create_error_response(self, error_message: str) -> Dict[str, Any]:
        return {
            "success": False,
            "error": error_message,
            "response": None,
            "sources": [],
            "caveats": [],
            "confidence_score": 0.0,
            "requires_human_review": True
        }
    
    def format_workflow_results(self, state: MedicalWorkflowState) -> Dict[str, Any]:
        try:
            sources = self.extract_source_information(getattr(state, 'retrieved_documents', []))
            caveats = self.extract_caveat_information(getattr(state, 'caveats', []))
            
            return {
                "success": not state.has_errors(),
                "response": getattr(state, 'final_response', None) or "No response generated",
                "confidence_score": getattr(state, 'confidence_score', 0.0),
                "sources": sources,
                "caveats": caveats,
                "requires_human_review": state.needs_human_review(),
                "processing_time": getattr(state, 'total_processing_time', None),
                "query_type": state.query_type.value if getattr(state, 'query_type', None) else None,
                "medical_specialty": getattr(state, 'medical_specialty', None),
                "errors": getattr(state, 'errors', []),
                "warnings": getattr(state, 'warnings', []),
                "query_id": getattr(state, 'query_id', 'unknown'),
                "tools_used": [tool.name for tool in self.medical_tools]
            }
        except Exception as e:
            print(f"Error formatting workflow results: {str(e)}")
            return self.create_error_response(f"Error formatting results: {str(e)}")
    
    def extract_source_information(self, documents: list) -> list:
        sources = []
        for doc in documents:
            sources.append({
                "title": doc.get('title', 'Unknown'),
                "source": doc.get('source', 'Unknown'),
                "publication_date": doc.get('publication_date'),
                "relevance_score": doc.get('relevance_score', 0.0)
            })
        return sources
    
    def extract_caveat_information(self, caveats: list) -> list:
        caveat_info = []
        for caveat in caveats:
            caveat_info.append({
                "type": caveat.get('type'),
                "description": caveat.get('description'),
                "severity": caveat.get('severity', 'medium')
            })
        return caveat_info
    
    def get_available_tools(self) -> list:
        return [tool.name for tool in self.medical_tools] 