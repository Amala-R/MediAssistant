from typing import List, Dict, Any
from src.workflow.state import MedicalWorkflowState
from src.tools.medical_tools import (
    generate_differential_diagnosis_tool,
    calculate_diagnosis_probability_tool,
    identify_red_flags_tool,
    suggest_diagnostic_tests_tool
)
from configs.constants import (
    WorkflowState as WorkflowStateEnum,
    SYMPTOM_KEYWORDS,
    CRITICAL_SYMPTOMS,
    SEVERITY_INDICATORS
)

class DiagnosisAssistantNode:
    def execute(self, state: MedicalWorkflowState) -> MedicalWorkflowState:
        try:
            symptoms_analysis = self.analyze_patient_symptoms(state)
            differential_diagnoses = self.generate_differential_diagnoses(state, symptoms_analysis)
            diagnosis_probabilities = self.calculate_diagnosis_probabilities(differential_diagnoses, state)
            
            red_flags = self.identify_critical_red_flags(state, symptoms_analysis)
            diagnostic_recommendations = self.suggest_diagnostic_workup(differential_diagnoses, state)
            
            self.update_state_with_diagnosis_insights(state, {
                "symptoms_analysis": symptoms_analysis,
                "differential_diagnoses": differential_diagnoses,
                "diagnosis_probabilities": diagnosis_probabilities,
                "red_flags": red_flags,
                "diagnostic_recommendations": diagnostic_recommendations
            })
            
            self.determine_next_workflow_step(state)
            return state
            
        except Exception as e:
            state.add_error(f"Diagnosis assistance failed: {str(e)}")
            state.should_continue = False
            return state
    
    def analyze_patient_symptoms(self, state: MedicalWorkflowState) -> Dict[str, Any]:
        symptoms_data = {
            "presenting_symptoms": self.extract_symptoms_from_query(state.original_query),
            "symptom_history": self.get_symptom_history_from_patient_data(state),
            "symptom_patterns": self.identify_symptom_patterns(state),
            "symptom_severity": self.assess_symptom_severity(state)
        }
        
        return symptoms_data
    
    def extract_symptoms_from_query(self, query: str) -> List[str]:
        query_lower = query.lower()
        found_symptoms = []
        
        for symptom in SYMPTOM_KEYWORDS:
            if symptom in query_lower:
                found_symptoms.append(symptom)
        
        return found_symptoms
    
    def get_symptom_history_from_patient_data(self, state: MedicalWorkflowState) -> List[Dict[str, Any]]:
        if not hasattr(state, 'patient_history') or not state.patient_history:
            return []
        
        symptom_history = []
        for record in state.patient_history:
            if record.get('symptoms'):
                symptom_history.append({
                    "date": record.get('created_at'),
                    "symptoms": record.get('symptoms'),
                    "severity": record.get('severity', 'unknown'),
                    "duration": record.get('duration', 'unknown')
                })
        
        return symptom_history
    
    def identify_symptom_patterns(self, state: MedicalWorkflowState) -> Dict[str, Any]:
        if not hasattr(state, 'differential_diagnosis_context'):
            return {}
        
        context = state.differential_diagnosis_context
        patterns = {
            "chronic_symptoms": self.identify_chronic_patterns(context.get('symptom_history', [])),
            "acute_symptoms": self.identify_acute_patterns(context.get('symptom_history', [])),
            "symptom_clusters": self.identify_symptom_clusters(context.get('symptom_history', []))
        }
        
        return patterns
    
    def identify_chronic_patterns(self, symptom_history: List[str]) -> List[str]:
        chronic_indicators = ["chronic", "persistent", "ongoing", "recurring", "months", "years"]
        chronic_symptoms = []
        
        for symptom in symptom_history:
            if any(indicator in symptom.lower() for indicator in chronic_indicators):
                chronic_symptoms.append(symptom)
        
        return chronic_symptoms
    
    def identify_acute_patterns(self, symptom_history: List[str]) -> List[str]:
        acute_indicators = ["sudden", "acute", "severe", "rapid", "immediate", "hours", "days"]
        acute_symptoms = []
        
        for symptom in symptom_history:
            if any(indicator in symptom.lower() for indicator in acute_indicators):
                acute_symptoms.append(symptom)
        
        return acute_symptoms
    
    def identify_symptom_clusters(self, symptom_history: List[str]) -> List[Dict[str, Any]]:
        clusters = [
            {
                "name": "cardiovascular",
                "symptoms": ["chest pain", "shortness of breath", "palpitations", "swelling"],
                "matches": []
            },
            {
                "name": "gastrointestinal", 
                "symptoms": ["nausea", "vomiting", "diarrhea", "abdominal pain"],
                "matches": []
            },
            {
                "name": "neurological",
                "symptoms": ["headache", "dizziness", "weakness", "numbness"],
                "matches": []
            }
        ]
        
        for cluster in clusters:
            for symptom in symptom_history:
                for cluster_symptom in cluster["symptoms"]:
                    if cluster_symptom in symptom.lower():
                        cluster["matches"].append(symptom)
        
        return [cluster for cluster in clusters if cluster["matches"]]
    
    def assess_symptom_severity(self, state: MedicalWorkflowState) -> str:
        query_lower = state.original_query.lower()
        
        for severity, indicators in SEVERITY_INDICATORS.items():
            if any(indicator in query_lower for indicator in indicators):
                return severity
        
        return "unknown"
    
    def generate_differential_diagnoses(self, state: MedicalWorkflowState, symptoms_analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        diagnosis_context = {
            "symptoms": symptoms_analysis,
            "patient_history": getattr(state, 'patient_history', []),
            "patient_conditions": getattr(state, 'patient_conditions', []),
            "retrieved_documents": state.retrieved_documents,
            "medical_specialty": state.medical_specialty
        }
        
        return generate_differential_diagnosis_tool.invoke({"diagnosis_context": diagnosis_context})
    
    def calculate_diagnosis_probabilities(self, differential_diagnoses: List[Dict[str, Any]], state: MedicalWorkflowState) -> List[Dict[str, Any]]:
        probability_context = {
            "diagnoses": differential_diagnoses,
            "patient_risk_factors": getattr(state, 'patient_risk_factors', {}),
            "symptom_severity": self.assess_symptom_severity(state),
            "evidence_quality": getattr(state, 'evidence_quality', {})
        }
        
        return calculate_diagnosis_probability_tool.invoke({"probability_context": probability_context})
    
    def identify_critical_red_flags(self, state: MedicalWorkflowState, symptoms_analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        red_flag_context = {
            "symptoms": symptoms_analysis,
            "patient_age": self.extract_patient_age(state),
            "patient_conditions": getattr(state, 'patient_conditions', []),
            "symptom_severity": symptoms_analysis.get("symptom_severity", "unknown")
        }
        
        return identify_red_flags_tool.invoke({"red_flag_context": red_flag_context})
    
    def extract_patient_age(self, state: MedicalWorkflowState) -> int:
        if hasattr(state, 'patient_conditions'):
            for condition in state.patient_conditions:
                if condition.get('type') == 'demographic' and 'age' in condition:
                    return condition.get('age', 0)
        return 0
    
    def suggest_diagnostic_workup(self, differential_diagnoses: List[Dict[str, Any]], state: MedicalWorkflowState) -> List[Dict[str, Any]]:
        diagnostic_context = {
            "differential_diagnoses": differential_diagnoses,
            "patient_history": getattr(state, 'patient_history', []),
            "current_symptoms": self.extract_symptoms_from_query(state.original_query),
            "medical_specialty": state.medical_specialty
        }
        
        return suggest_diagnostic_tests_tool.invoke({"diagnostic_context": diagnostic_context})
    
    def update_state_with_diagnosis_insights(self, state: MedicalWorkflowState, diagnosis_data: Dict[str, Any]):
        state.diagnosis_assistance = diagnosis_data
        state.differential_diagnoses = diagnosis_data["differential_diagnoses"]
        state.diagnosis_probabilities = diagnosis_data["diagnosis_probabilities"]
        state.red_flags = diagnosis_data["red_flags"]
        state.diagnostic_recommendations = diagnosis_data["diagnostic_recommendations"]
        
        if diagnosis_data["red_flags"]:
            state.requires_human_review = True
            state.add_caveat("critical_findings", "Red flag symptoms identified - immediate medical attention recommended")
    
    def determine_next_workflow_step(self, state: MedicalWorkflowState):
        if state.red_flags:
            state.next_node = "urgent_care_advisor"
        else:
            state.next_node = "llm_generator"
    
    def get_node_name(self) -> str:
        return "diagnosis_assistant" 