from typing import List, Dict, Any
from datetime import datetime

from src.workflow.state import MedicalWorkflowState
from configs.constants import WorkflowState as WorkflowStateEnum

class OutputFormatterNode:
    def __init__(self):
        pass
        
    def execute(self, state: MedicalWorkflowState) -> MedicalWorkflowState:
        try:
            # Format the final response
            formatted_response = self._format_response(state)
            
            # Extract source citations
            sources_cited = self._extract_source_citations(state.retrieved_documents)
            
            # Generate recommendations
            recommendations = self._generate_recommendations(state)
            
            # Create a new state instance with the updates using Pydantic's model_copy
            # This is the correct way to update Pydantic models in LangGraph
            updated_state = state.model_copy(update={
                "final_response": formatted_response,
                "sources_cited": sources_cited,
                "recommendations": recommendations,
                "current_state": WorkflowStateEnum.COMPLETED,
                "should_continue": False
            })
            
            return updated_state
            
        except Exception as e:
            print(f"Output formatter error: {str(e)}")
            import traceback
            traceback.print_exc()
            # Use model_copy for error state too
            error_state = state.model_copy(update={
                "errors": state.errors + [f"Output formatting failed: {str(e)}"],
                "should_continue": False
            })
            return error_state
    
    def _format_response(self, state: MedicalWorkflowState) -> str:
        if not state.llm_response:
            return self._generate_default_response(state.original_query)
        
        formatted_parts = []
        
        if state.query_type or state.medical_specialty:
            header_parts = []
            if state.query_type:
                header_parts.append(f"Query Type: {state.query_type.value}")
            if state.medical_specialty:
                header_parts.append(f"Specialty: {state.medical_specialty}")
            formatted_parts.append(" | ".join(header_parts))
            formatted_parts.append("")
        
        formatted_parts.append(state.llm_response)
        
        if state.confidence_score > 0:
            formatted_parts.append("")
            formatted_parts.append(f"Confidence Score: {state.confidence_score:.1%}")
        
        return "\n".join(formatted_parts)
    
    def _generate_default_response(self, query: str) -> str:
        return "I apologize, but I'm currently unable to process your medical query due to system limitations. Please consult with a qualified healthcare professional for proper medical evaluation and treatment recommendations. For urgent symptoms, seek immediate medical attention. This system is for educational purposes only."
    
    def _format_confidence_indicator(self, confidence_score: float) -> str:
        """Format confidence score into human-readable text"""
        if confidence_score >= 0.8:
            return f"High ({confidence_score:.1%}) - Strong evidence support"
        elif confidence_score >= 0.6:
            return f"Moderate ({confidence_score:.1%}) - Reasonable evidence support"
        elif confidence_score >= 0.4:
            return f"Low ({confidence_score:.1%}) - Limited evidence support"
        else:
            return f"Very Low ({confidence_score:.1%}) - Insufficient evidence"
    
    def _get_severity_indicator(self, severity: str) -> str:
        """Get emoji indicator for caveat severity"""
        severity_indicators = {
            "low": "ℹ️",
            "medium": "⚠️",
            "high": "🚨"
        }
        return severity_indicators.get(severity, "⚠️")
    
    def _extract_source_citations(self, documents: List[Dict[str, Any]]) -> List[str]:
        """Extract formatted source citations"""
        citations = []
        
        for i, doc in enumerate(documents, 1):
            title = doc.get('title', 'Unknown Title')
            source = doc.get('source', 'Unknown Source')
            pub_date = doc.get('publication_date')
            
            # Format publication date
            date_str = ""
            if pub_date:
                try:
                    if isinstance(pub_date, str):
                        pub_date = datetime.fromisoformat(pub_date.replace('Z', '+00:00'))
                    date_str = f" ({pub_date.year})"
                except:
                    pass
            
            # Create citation
            citation = f"{i}. {title} - {source.title()}{date_str}"
            citations.append(citation)
        
        return citations
    
    def _generate_recommendations(self, state: MedicalWorkflowState) -> List[str]:
        """Generate actionable recommendations based on the query and response"""
        recommendations = []
        
        # Base recommendation
        recommendations.append("Consult with a qualified healthcare professional for personalized medical advice")
        
        # Query-type specific recommendations
        if state.query_type:
            if state.query_type.value == "diagnosis":
                recommendations.append("Seek proper medical examination and diagnostic testing")
                recommendations.append("Provide complete medical history to your healthcare provider")
            elif state.query_type.value == "treatment":
                recommendations.append("Discuss treatment options with your healthcare provider")
                recommendations.append("Consider potential side effects and contraindications")
            elif state.query_type.value == "medication":
                recommendations.append("Verify medication dosages and interactions with a pharmacist")
                recommendations.append("Report any adverse reactions to your healthcare provider")
        
        # Specialty-specific recommendations
        if state.medical_specialty and state.medical_specialty != "general":
            recommendations.append(f"Consider consultation with a {state.medical_specialty} specialist")
        
        # Confidence-based recommendations
        if state.confidence_score < 0.5:
            recommendations.append("Seek multiple professional opinions due to complexity of the query")
        
        # Caveat-based recommendations
        if state.caveats:
            high_severity_caveats = [c for c in state.caveats if c.get('severity') == 'high']
            if high_severity_caveats:
                recommendations.append("Exercise extra caution due to identified high-priority concerns")
        
        return recommendations
    
    def get_node_name(self) -> str:
        return "output_formatter" 