from typing import List, Dict, Any

from src.workflow.state import MedicalWorkflowState
from src.tools.medical_tools import (
    check_contradictory_sources_tool,
    check_outdated_sources_tool
)
from src.config.config import Config
from configs.constants import CaveatType, WorkflowState as WorkflowStateEnum

class CaveatCheckerNode:
    def __init__(self):
        self.config = Config()
        self.load_caveat_configuration()
        
    def load_caveat_configuration(self):
        caveat_config = self.config.get('caveats')
        self.outdated_threshold = caveat_config['outdated_threshold_days']
        self.min_sources_required = caveat_config['min_sources_required']
        
    def execute(self, state: MedicalWorkflowState) -> MedicalWorkflowState:
        try:
            self.perform_comprehensive_caveat_analysis(state)
            self.assess_human_review_requirement(state)
            self.update_workflow_completion_state(state)
            
            return state
            
        except Exception as e:
            state.add_error(f"Caveat checking failed: {str(e)}")
            state.should_continue = False
            return state
    
    def perform_comprehensive_caveat_analysis(self, state: MedicalWorkflowState):
        self.check_for_outdated_information(state)
        self.check_for_contradictory_sources(state)
        self.check_for_insufficient_evidence(state)
        self.check_for_low_confidence_response(state)
    
    def check_for_outdated_information(self, state: MedicalWorkflowState):
        outdated_results = check_outdated_sources_tool.invoke({
            "documents": state.retrieved_documents,
            "threshold_days": self.outdated_threshold
        })
        
        self.process_outdated_source_results(state, outdated_results)
    
    def process_outdated_source_results(self, state: MedicalWorkflowState, outdated_results: List[Dict[str, Any]]):
        if not outdated_results:
            return
        
        oldest_result = max(outdated_results, key=lambda x: self.extract_days_from_description(x['description']))
        caveat_description = self.create_comprehensive_outdated_description(outdated_results)
        severity = self.determine_outdated_severity(oldest_result)
        
        state.add_caveat(CaveatType.OUTDATED_INFORMATION, caveat_description, severity)
    
    def extract_days_from_description(self, description: str) -> int:
        import re
        match = re.search(r'(\d+) days old', description)
        return int(match.group(1)) if match else 0
    
    def create_comprehensive_outdated_description(self, outdated_results: List[Dict[str, Any]]) -> str:
        count = len(outdated_results)
        return (
            f"{count} source(s) contain outdated information. "
            f"Medical knowledge evolves rapidly, so please verify with recent literature."
        )
    
    def determine_outdated_severity(self, result: Dict[str, Any]) -> str:
        return result.get('severity', 'medium')
    
    def check_for_contradictory_sources(self, state: MedicalWorkflowState):
        contradiction_results = check_contradictory_sources_tool.invoke({
            "documents": state.retrieved_documents
        })
        
        self.process_contradiction_results(state, contradiction_results)
    
    def process_contradiction_results(self, state: MedicalWorkflowState, contradiction_results: List[Dict[str, Any]]):
        for contradiction in contradiction_results:
            state.add_caveat(
                CaveatType.CONTRADICTORY_SOURCES,
                contradiction['description'],
                contradiction['severity']
            )
    
    def check_for_insufficient_evidence(self, state: MedicalWorkflowState):
        num_sources = len(state.retrieved_documents)
        
        if num_sources < self.min_sources_required:
            self.add_insufficient_sources_caveat(state, num_sources)
        
        self.check_for_low_quality_sources(state)
    
    def add_insufficient_sources_caveat(self, state: MedicalWorkflowState, num_sources: int):
        caveat_description = (
            f"Limited evidence available. Only {num_sources} relevant sources found. "
            f"Recommendations should be interpreted with caution and verified with additional sources."
        )
        severity = "high" if num_sources == 0 else "medium"
        state.add_caveat(CaveatType.INSUFFICIENT_EVIDENCE, caveat_description, severity)
    
    def check_for_low_quality_sources(self, state: MedicalWorkflowState):
        low_quality_indicators = self.get_low_quality_source_indicators()
        low_quality_sources = self.identify_low_quality_sources(state.retrieved_documents, low_quality_indicators)
        
        if low_quality_sources:
            self.add_low_quality_sources_caveat(state, low_quality_sources)
    
    def get_low_quality_source_indicators(self) -> List[str]:
        return ["blog", "forum", "opinion", "editorial"]
    
    def identify_low_quality_sources(self, documents: List[Dict[str, Any]], indicators: List[str]) -> List[str]:
        low_quality_sources = []
        
        for doc in documents:
            title_content = f"{doc.get('title', '')} {doc.get('content', '')}".lower()
            if any(indicator in title_content for indicator in indicators):
                low_quality_sources.append(doc.get('title', 'Unknown'))
        
        return low_quality_sources
    
    def add_low_quality_sources_caveat(self, state: MedicalWorkflowState, low_quality_sources: List[str]):
        source_list = self.format_source_list_for_display(low_quality_sources)
        caveat_description = (
            f"Some sources may be of lower quality (opinions, editorials, etc.): "
            f"{source_list}. "
            f"Prioritize peer-reviewed research and clinical guidelines."
        )
        state.add_caveat(CaveatType.INSUFFICIENT_EVIDENCE, caveat_description, "medium")
    
    def format_source_list_for_display(self, sources: List[str]) -> str:
        if len(sources) <= 3:
            return ', '.join(sources)
        return ', '.join(sources[:3]) + '...'
    
    def check_for_low_confidence_response(self, state: MedicalWorkflowState):
        confidence_threshold = self.config.get('workflow')['confidence_threshold']
        
        if state.confidence_score < confidence_threshold:
            self.add_low_confidence_caveat(state)
    
    def add_low_confidence_caveat(self, state: MedicalWorkflowState):
        caveat_description = (
            f"Low confidence in response (score: {state.confidence_score:.2f}). "
            f"This may indicate uncertainty in the available evidence or complexity of the query. "
            f"Professional medical consultation is strongly recommended."
        )
        severity = "high" if state.confidence_score < 0.3 else "medium"
        state.add_caveat(CaveatType.LOW_CONFIDENCE, caveat_description, severity)
    
    def assess_human_review_requirement(self, state: MedicalWorkflowState):
        requires_review = self.determine_if_human_review_needed(state)
        
        if requires_review:
            state.requires_human_review = True
            state.add_warning("Human review recommended due to identified caveats")
    
    def determine_if_human_review_needed(self, state: MedicalWorkflowState) -> bool:
        high_severity_count = self.count_high_severity_caveats(state.caveats)
        medium_severity_count = self.count_medium_severity_caveats(state.caveats)
        
        return (
            high_severity_count > 0 or 
            medium_severity_count >= 3 or 
            state.confidence_score < 0.3 or
            CaveatType.CONTRADICTORY_SOURCES in state.caveat_flags
        )
    
    def count_high_severity_caveats(self, caveats: List[Dict[str, Any]]) -> int:
        return len([caveat for caveat in caveats if caveat.get('severity') == 'high'])
    
    def count_medium_severity_caveats(self, caveats: List[Dict[str, Any]]) -> int:
        return len([caveat for caveat in caveats if caveat.get('severity') == 'medium'])
    
    def update_workflow_completion_state(self, state: MedicalWorkflowState):
        state.current_state = WorkflowStateEnum.CAVEATS_CHECKED
        state.next_node = "output_formatter"
    
    def get_node_name(self) -> str:
        return "caveat_checker" 