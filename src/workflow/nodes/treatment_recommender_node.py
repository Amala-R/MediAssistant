from typing import List, Dict, Any
from src.workflow.state import MedicalWorkflowState
from src.tools.medical_tools import (
    generate_treatment_recommendations_tool,
    check_treatment_contraindications_tool,
    analyze_treatment_effectiveness_tool,
    suggest_medication_adjustments_tool
)
from configs.constants import WorkflowState as WorkflowStateEnum

class TreatmentRecommenderNode:
    def execute(self, state: MedicalWorkflowState) -> MedicalWorkflowState:
        try:
            treatment_context = self.build_comprehensive_treatment_context(state)
            treatment_options = self.generate_evidence_based_treatments(treatment_context)
            contraindication_analysis = self.analyze_treatment_safety(treatment_options, state)
            
            effectiveness_predictions = self.predict_treatment_effectiveness(treatment_options, state)
            medication_recommendations = self.generate_medication_guidance(state, treatment_options)
            
            self.update_state_with_treatment_recommendations(state, {
                "treatment_context": treatment_context,
                "treatment_options": treatment_options,
                "contraindication_analysis": contraindication_analysis,
                "effectiveness_predictions": effectiveness_predictions,
                "medication_recommendations": medication_recommendations
            })
            
            self.determine_next_workflow_step(state)
            return state
            
        except Exception as e:
            state.add_error(f"Treatment recommendation failed: {str(e)}")
            state.should_continue = False
            return state
    
    def build_comprehensive_treatment_context(self, state: MedicalWorkflowState) -> Dict[str, Any]:
        context = {
            "primary_condition": self.identify_primary_condition(state),
            "comorbidities": self.extract_comorbidities(state),
            "current_treatments": self.get_current_treatments(state),
            "treatment_history": self.analyze_treatment_history(state),
            "patient_preferences": self.extract_patient_preferences(state),
            "contraindications": self.identify_absolute_contraindications(state)
        }
        
        return context
    
    def identify_primary_condition(self, state: MedicalWorkflowState) -> Dict[str, Any]:
        if hasattr(state, 'differential_diagnoses') and state.differential_diagnoses:
            primary_diagnosis = max(state.differential_diagnoses, 
                                  key=lambda x: x.get('probability', 0))
            return primary_diagnosis
        
        if hasattr(state, 'patient_conditions') and state.patient_conditions:
            return state.patient_conditions[0]
        
        return {"name": "unknown", "severity": "unknown"}
    
    def extract_comorbidities(self, state: MedicalWorkflowState) -> List[Dict[str, Any]]:
        if not hasattr(state, 'patient_conditions'):
            return []
        
        comorbidities = []
        for condition in state.patient_conditions:
            if condition.get('type') != 'primary':
                comorbidities.append({
                    "name": condition.get('name'),
                    "severity": condition.get('severity', 'unknown'),
                    "controlled": condition.get('controlled', False),
                    "impact_on_treatment": self.assess_treatment_impact(condition)
                })
        
        return comorbidities
    
    def assess_treatment_impact(self, condition: Dict[str, Any]) -> str:
        high_impact_conditions = [
            "kidney disease", "liver disease", "heart failure", 
            "pregnancy", "severe allergies"
        ]
        
        condition_name = (condition.get('name') or '').lower()
        
        for high_impact in high_impact_conditions:
            if high_impact in condition_name:
                return "high"
        
        return "moderate" if condition.get('severity') == 'severe' else "low"
    
    def get_current_treatments(self, state: MedicalWorkflowState) -> List[Dict[str, Any]]:
        current_treatments = []
        
        if hasattr(state, 'patient_medications') and state.patient_medications:
            for medication in state.patient_medications:
                current_treatments.append({
                    "type": "medication",
                    "name": medication.get('name'),
                    "dosage": medication.get('dosage'),
                    "frequency": medication.get('frequency'),
                    "effectiveness": medication.get('effectiveness', 'unknown'),
                    "side_effects": medication.get('side_effects', [])
                })
        
        return current_treatments
    
    def analyze_treatment_history(self, state: MedicalWorkflowState) -> Dict[str, Any]:
        if not hasattr(state, 'patient_history'):
            return {"successful_treatments": [], "failed_treatments": [], "patterns": []}
        
        successful_treatments = []
        failed_treatments = []
        
        for record in state.patient_history:
            treatment = record.get('treatment')
            outcome = record.get('outcome')
            
            if treatment and outcome:
                outcome_lower = outcome.lower()
                if 'improved' in outcome_lower or 'successful' in outcome_lower or 'effective' in outcome_lower:
                    successful_treatments.append(treatment)
                elif 'failed' in outcome_lower or 'ineffective' in outcome_lower or 'adverse' in outcome_lower:
                    failed_treatments.append(treatment)
        
        return {
            "successful_treatments": successful_treatments,
            "failed_treatments": failed_treatments,
            "patterns": self.identify_treatment_patterns(successful_treatments, failed_treatments)
        }
    
    def identify_treatment_patterns(self, successful: List[str], failed: List[str]) -> List[str]:
        patterns = []
        
        if len(successful) > len(failed):
            patterns.append("generally_responsive_to_treatment")
        
        medication_classes = {
            "antibiotics": ["antibiotic", "penicillin", "amoxicillin"],
            "pain_relievers": ["ibuprofen", "acetaminophen", "aspirin"],
            "antidepressants": ["ssri", "antidepressant", "sertraline"]
        }
        
        for class_name, medications in medication_classes.items():
            successful_in_class = sum(1 for med in successful if med and any(m in med.lower() for m in medications))
            if successful_in_class >= 2:
                patterns.append(f"responds_well_to_{class_name}")
        
        return patterns
    
    def extract_patient_preferences(self, state: MedicalWorkflowState) -> Dict[str, Any]:
        preferences = {
            "prefers_oral_medications": True,
            "lifestyle_modifications_acceptable": True,
            "injection_tolerance": "unknown",
            "cost_sensitivity": "unknown"
        }
        
        if hasattr(state, 'patient_history'):
            for record in state.patient_history:
                notes = (record.get('notes') or '').lower()
                if 'refuses injections' in notes:
                    preferences["injection_tolerance"] = "low"
                elif 'cost concern' in notes:
                    preferences["cost_sensitivity"] = "high"
        
        return preferences
    
    def identify_absolute_contraindications(self, state: MedicalWorkflowState) -> List[str]:
        contraindications = []
        
        if hasattr(state, 'patient_conditions'):
            for condition in state.patient_conditions:
                if condition.get('type') == 'allergy':
                    contraindications.append(f"allergy_to_{condition.get('allergen', 'unknown')}")
                elif condition.get('name') == 'pregnancy':
                    contraindications.append("pregnancy")
                elif 'kidney' in (condition.get('name') or '').lower():
                    contraindications.append("renal_impairment")
                elif 'liver' in (condition.get('name') or '').lower():
                    contraindications.append("hepatic_impairment")
        
        return contraindications
    
    def generate_evidence_based_treatments(self, treatment_context: Dict[str, Any]) -> List[Dict[str, Any]]:
        return generate_treatment_recommendations_tool.invoke({"treatment_context": treatment_context})
    
    def analyze_treatment_safety(self, treatment_options: List[Dict[str, Any]], state: MedicalWorkflowState) -> Dict[str, Any]:
        safety_context = {
            "treatment_options": treatment_options,
            "patient_conditions": getattr(state, 'patient_conditions', []),
            "current_medications": getattr(state, 'patient_medications', []),
            "contraindications": self.identify_absolute_contraindications(state)
        }
        
        return check_treatment_contraindications_tool.invoke({"safety_context": safety_context})
    
    def predict_treatment_effectiveness(self, treatment_options: List[Dict[str, Any]], state: MedicalWorkflowState) -> Dict[str, Any]:
        effectiveness_context = {
            "treatment_options": treatment_options,
            "patient_profile": self.build_patient_profile(state),
            "treatment_history": self.analyze_treatment_history(state),
            "evidence_quality": getattr(state, 'evidence_quality', {})
        }
        
        return analyze_treatment_effectiveness_tool.invoke({"effectiveness_context": effectiveness_context})
    
    def build_patient_profile(self, state: MedicalWorkflowState) -> Dict[str, Any]:
        profile = {
            "age_group": self.determine_age_group(state),
            "comorbidity_burden": self.calculate_comorbidity_burden(state),
            "medication_compliance": self.assess_medication_compliance(state),
            "lifestyle_factors": self.extract_lifestyle_factors(state)
        }
        
        return profile
    
    def determine_age_group(self, state: MedicalWorkflowState) -> str:
        age = self.extract_patient_age(state)
        
        if age < 18:
            return "pediatric"
        elif age < 65:
            return "adult"
        else:
            return "geriatric"
    
    def extract_patient_age(self, state: MedicalWorkflowState) -> int:
        if hasattr(state, 'patient_conditions'):
            for condition in state.patient_conditions:
                if condition.get('type') == 'demographic' and 'age' in condition:
                    return condition.get('age', 0)
        return 0
    
    def calculate_comorbidity_burden(self, state: MedicalWorkflowState) -> str:
        if not hasattr(state, 'patient_conditions'):
            return "low"
        
        condition_count = len(state.patient_conditions)
        
        if condition_count >= 5:
            return "high"
        elif condition_count >= 3:
            return "moderate"
        else:
            return "low"
    
    def assess_medication_compliance(self, state: MedicalWorkflowState) -> str:
        if not hasattr(state, 'patient_history'):
            return "unknown"
        
        compliance_indicators = 0
        total_records = len(state.patient_history)
        
        for record in state.patient_history:
            notes = (record.get('notes') or '').lower()
            if any(indicator in notes for indicator in ['compliant', 'adherent', 'taking as prescribed']):
                compliance_indicators += 1
            elif any(indicator in notes for indicator in ['non-compliant', 'missed doses', 'stopped taking']):
                compliance_indicators -= 1
        
        if total_records == 0:
            return "unknown"
        
        compliance_ratio = compliance_indicators / total_records
        
        if compliance_ratio > 0.5:
            return "high"
        elif compliance_ratio > 0:
            return "moderate"
        else:
            return "low"
    
    def extract_lifestyle_factors(self, state: MedicalWorkflowState) -> List[str]:
        lifestyle_factors = []
        
        if hasattr(state, 'patient_conditions'):
            for condition in state.patient_conditions:
                condition_name = (condition.get('name') or '').lower()
                if 'smoking' in condition_name:
                    lifestyle_factors.append("smoker")
                elif 'alcohol' in condition_name:
                    lifestyle_factors.append("alcohol_use")
                elif 'obesity' in condition_name:
                    lifestyle_factors.append("obesity")
                elif 'sedentary' in condition_name:
                    lifestyle_factors.append("sedentary_lifestyle")
        
        return lifestyle_factors
    
    def generate_medication_guidance(self, state: MedicalWorkflowState, treatment_options: List[Dict[str, Any]]) -> Dict[str, Any]:
        medication_context = {
            "current_medications": getattr(state, 'patient_medications', []),
            "proposed_treatments": treatment_options,
            "patient_conditions": getattr(state, 'patient_conditions', [])
        }
        
        return suggest_medication_adjustments_tool.invoke({"medication_context": medication_context})
    
    def update_state_with_treatment_recommendations(self, state: MedicalWorkflowState, treatment_data: Dict[str, Any]):
        state.treatment_recommendations = treatment_data
        state.recommended_treatments = treatment_data["treatment_options"]
        state.treatment_safety_analysis = treatment_data["contraindication_analysis"]
        state.treatment_effectiveness_predictions = treatment_data["effectiveness_predictions"]
        state.medication_guidance = treatment_data["medication_recommendations"]
        
        if treatment_data["contraindication_analysis"].get("high_risk_treatments"):
            state.requires_human_review = True
            state.add_caveat("treatment_safety", "High-risk treatment options identified - specialist consultation recommended")
    
    def determine_next_workflow_step(self, state: MedicalWorkflowState):
        state.next_node = "llm_generator"
    
    def get_node_name(self) -> str:
        return "treatment_recommender" 