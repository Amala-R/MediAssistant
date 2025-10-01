from typing import Dict, Any, List
from src.workflow.state import MedicalWorkflowState
from src.tools.medical_tools import (
    retrieve_patient_history_tool,
    retrieve_patient_medications_tool,
    retrieve_patient_conditions_tool,
    analyze_patient_risk_factors_tool
)
from configs.constants import WorkflowState as WorkflowStateEnum

class PatientContextNode:
    def execute(self, state: MedicalWorkflowState) -> MedicalWorkflowState:
        try:
            if not state.patient_id:
                self.handle_no_patient_context(state)
                return state
            
            patient_data = self.gather_comprehensive_patient_data(state.patient_id)
            self.integrate_patient_context_into_state(state, patient_data)
            self.analyze_query_with_patient_context(state, patient_data)
            self.determine_next_workflow_step(state)
            return state
            
        except Exception as e:
            print(f"Patient context node error: {str(e)}")
            import traceback
            traceback.print_exc()
            state.add_error(f"Patient context analysis failed: {str(e)}")
            state.should_continue = False
            return state
    
    def handle_no_patient_context(self, state: MedicalWorkflowState):
        state.add_warning("No patient ID provided - using general medical guidance")
        state.next_node = "multi_source_retrieval"
    
    def gather_comprehensive_patient_data(self, patient_id: str) -> Dict[str, Any]:
        history = self.retrieve_patient_medical_history(patient_id)
        medications = self.retrieve_current_medications(patient_id)
        conditions = self.retrieve_medical_conditions(patient_id)
        risk_factors = self.analyze_risk_factors(patient_id, history, conditions)
        
        return {
            "history": history,
            "medications": medications,
            "conditions": conditions,
            "risk_factors": risk_factors
        }
    
    def retrieve_patient_medical_history(self, patient_id: str) -> List[Dict[str, Any]]:
        print(f"Retrieving history for patient: {patient_id}")
        try:
            result = retrieve_patient_history_tool.invoke({"patient_id": patient_id, "limit": 20})
            print(f"History result type: {type(result)}, length: {len(result) if isinstance(result, list) else 'N/A'}")
            return result
        except Exception as e:
            print(f"Error retrieving patient history: {str(e)}")
            return []
    
    def retrieve_current_medications(self, patient_id: str) -> List[Dict[str, Any]]:
        print(f"Retrieving medications for patient: {patient_id}")
        try:
            result = retrieve_patient_medications_tool.invoke({"patient_id": patient_id})
            print(f"Medications result type: {type(result)}, length: {len(result) if isinstance(result, list) else 'N/A'}")
            return result
        except Exception as e:
            print(f"Error retrieving patient medications: {str(e)}")
            return []
    
    def retrieve_medical_conditions(self, patient_id: str) -> List[Dict[str, Any]]:
        print(f"Retrieving conditions for patient: {patient_id}")
        try:
            result = retrieve_patient_conditions_tool.invoke({"patient_id": patient_id})
            print(f"Conditions result type: {type(result)}, length: {len(result) if isinstance(result, list) else 'N/A'}")
            return result
        except Exception as e:
            print(f"Error retrieving patient conditions: {str(e)}")
            return []
    
    def analyze_risk_factors(self, patient_id: str, history: List, conditions: List) -> Dict[str, Any]:
        print(f"Analyzing risk factors for patient: {patient_id}")
        try:
            result = analyze_patient_risk_factors_tool.invoke({
            "patient_id": patient_id,
            "history": history,
            "conditions": conditions
        })
            print(f"Risk factors result type: {type(result)}")
            return result
        except Exception as e:
            print(f"Error analyzing risk factors: {str(e)}")
            return {"high_risk_factors": [], "moderate_risk_factors": [], "protective_factors": []}
    
    def integrate_patient_context_into_state(self, state: MedicalWorkflowState, patient_data: Dict[str, Any]):
        state.patient_history = patient_data["history"]
        state.patient_medications = patient_data["medications"]
        state.patient_conditions = patient_data["conditions"]
        state.patient_risk_factors = patient_data["risk_factors"]
    
    def analyze_query_with_patient_context(self, state: MedicalWorkflowState, patient_data: Dict[str, Any]):
        if self.is_diagnosis_query_with_symptoms(state):
            self.enhance_for_diagnosis_assistance(state, patient_data)
        elif self.is_treatment_query(state):
            self.enhance_for_treatment_recommendations(state, patient_data)
        elif self.is_medication_query(state):
            self.enhance_for_medication_guidance(state, patient_data)
    
    def is_diagnosis_query_with_symptoms(self, state: MedicalWorkflowState) -> bool:
        return (state.query_type and 
                state.query_type.value in ["diagnosis", "symptoms"])
    
    def is_treatment_query(self, state: MedicalWorkflowState) -> bool:
        return (state.query_type and 
                state.query_type.value == "treatment")
    
    def is_medication_query(self, state: MedicalWorkflowState) -> bool:
        return (state.query_type and 
                state.query_type.value == "medication")
    
    def enhance_for_diagnosis_assistance(self, state: MedicalWorkflowState, patient_data: Dict[str, Any]):
        state.requires_diagnosis_assistance = True
        state.differential_diagnosis_context = self.build_diagnosis_context(patient_data)
    
    def enhance_for_treatment_recommendations(self, state: MedicalWorkflowState, patient_data: Dict[str, Any]):
        state.requires_treatment_recommendations = True
        state.treatment_context = self.build_treatment_context(patient_data)
    
    def enhance_for_medication_guidance(self, state: MedicalWorkflowState, patient_data: Dict[str, Any]):
        state.requires_medication_analysis = True
        state.medication_context = self.build_medication_context(patient_data)
    
    def build_diagnosis_context(self, patient_data: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "existing_conditions": patient_data["conditions"],
            "symptom_history": self.extract_symptom_patterns(patient_data["history"]),
            "risk_factors": patient_data["risk_factors"],
            "family_history": self.extract_family_history(patient_data["history"])
        }
    
    def build_treatment_context(self, patient_data: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "current_medications": patient_data["medications"],
            "treatment_history": self.extract_treatment_outcomes(patient_data["history"]),
            "contraindications": self.identify_contraindications(patient_data),
            "allergies": self.extract_allergies(patient_data["conditions"])
        }
    
    def build_medication_context(self, patient_data: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "current_medications": patient_data["medications"],
            "drug_interactions": self.identify_potential_interactions(patient_data["medications"]),
            "adverse_reactions_history": self.extract_adverse_reactions(patient_data["history"])
        }
    
    def extract_symptom_patterns(self, history: List[Dict[str, Any]]) -> List[str]:
        return [item.get("symptoms", "") for item in history if item.get("symptoms")]
    
    def extract_family_history(self, history: List[Dict[str, Any]]) -> List[str]:
        return [item.get("family_history", "") for item in history if item.get("family_history")]
    
    def extract_treatment_outcomes(self, history: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        return [{"treatment": item.get("treatment"), "outcome": item.get("outcome")} 
                for item in history if item.get("treatment")]
    
    def identify_contraindications(self, patient_data: Dict[str, Any]) -> List[str]:
        contraindications = []
        for condition in patient_data["conditions"]:
            if condition.get("contraindications"):
                contraindications.extend(condition["contraindications"])
        return contraindications
    
    def extract_allergies(self, conditions: List[Dict[str, Any]]) -> List[str]:
        return [condition.get("allergen") for condition in conditions 
                if condition.get("type") == "allergy"]
    
    def identify_potential_interactions(self, medications: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        interactions = []
        for i, med1 in enumerate(medications):
            for med2 in medications[i+1:]:
                if self.check_drug_interaction(med1, med2):
                    interactions.append({"drug1": med1["name"], "drug2": med2["name"]})
        return interactions
    
    def check_drug_interaction(self, med1: Dict[str, Any], med2: Dict[str, Any]) -> bool:
        return False
    
    def extract_adverse_reactions(self, history: List[Dict[str, Any]]) -> List[str]:
        return [item.get("adverse_reaction") for item in history 
                if item.get("adverse_reaction")]
    
    def determine_next_workflow_step(self, state: MedicalWorkflowState):
        state.current_state = WorkflowStateEnum.PATIENT_CONTEXT_LOADED
        state.next_node = "multi_source_retrieval"
    
    def get_node_name(self) -> str:
        return "patient_context" 