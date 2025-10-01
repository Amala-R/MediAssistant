from openai import OpenAI
from typing import List, Dict, Any
import time

from src.workflow.state import MedicalWorkflowState
from src.tools.medical_tools import (
    generate_medical_response_tool,
    calculate_confidence_score_tool
)
from src.config.config import Config
from src.inference.lora_inference import MedicalLoRAInference
from configs.constants import WorkflowState as WorkflowStateEnum

class LLMGeneratorNode:
    def __init__(self):
        self.config = Config()
        self.load_llm_configuration()
        self.lora_inference = self.initialize_lora_if_enabled()
        
    def load_llm_configuration(self):
        self.model = self.config.get('llm')['model']
        self.use_lora = self.config.get('lora', {}).get('enabled', False)
        self.fallback_to_openai = self.config.get('lora', {}).get('fallback_to_openai', True)
    
    def initialize_lora_if_enabled(self):
        if not self.use_lora:
            return None
        
        try:
            from src.inference.lora_inference import MedicalLoRAInference
            lora_inference = MedicalLoRAInference()
            print("LoRA inference initialized successfully")
            return lora_inference
        except Exception as e:
            print(f"LoRA initialization failed: {e}")
            print("Falling back to OpenAI API")
            return None
        
    def execute(self, state: MedicalWorkflowState) -> MedicalWorkflowState:
        try:
            start_time = time.time()
            prompt = self.create_comprehensive_medical_prompt(state)
            
            if self.use_lora and self.lora_inference and hasattr(state, 'medical_specialty'):
                response_data = self.generate_lora_response(prompt, state.medical_specialty)
            else:
                response_data = self.generate_llm_response(prompt)
            
            confidence_score = self.calculate_response_confidence(response_data["response"], state)
            self.update_state_with_llm_results(state, response_data, confidence_score)
            self.determine_next_workflow_node(state)
            self.record_processing_duration(state, start_time)
            return state
            
        except Exception as e:
            print(f"LLM generation failed: {str(e)}")
            import traceback
            traceback.print_exc()
            self._set_fallback_response(state)
            state.should_continue = False
            return state
    
    def _set_fallback_response(self, state: MedicalWorkflowState):
        fallback_response = self._generate_fallback_medical_response(state.original_query)
        state.llm_response = fallback_response
        state.confidence_score = 0.3
        state.model_used = "fallback"
        from configs.constants import WorkflowState as WorkflowStateEnum
        state.current_state = WorkflowStateEnum.LLM_GENERATED
    
    def _generate_fallback_medical_response(self, query: str) -> str:
        return "I apologize, but I'm currently unable to process your medical query due to system limitations. Please consult with a qualified healthcare professional for proper medical evaluation and treatment recommendations. For urgent symptoms, seek immediate medical attention. This system is for educational purposes only."
    
    def create_comprehensive_medical_prompt(self, state: MedicalWorkflowState) -> str:
        context = self.build_document_context(state.retrieved_documents)
        system_prompt = self.build_medical_system_prompt(state)
        user_prompt = self.build_user_query_prompt(state.original_query, context)
        
        return f"{system_prompt}\n\n{user_prompt}"
    
    def build_document_context(self, documents: List[Dict[str, Any]]) -> str:
        if not documents:
            return "No relevant medical literature found."
        
        context_parts = []
        for i, doc in enumerate(documents[:5], 1):
            context_part = self.format_single_document_context(doc, i)
            context_parts.append(context_part.strip())
        
        return "\n\n".join(context_parts)
    
    def format_single_document_context(self, doc: Dict[str, Any], index: int) -> str:
        title = doc.get('title', 'Untitled')
        content = self.extract_and_truncate_content(doc)
        source = doc.get('source', 'Unknown')
        
        return f"""Document {index}:
Title: {title}
Source: {source}
Content: {content}"""
    
    def extract_and_truncate_content(self, doc: Dict[str, Any]) -> str:
        content = doc.get('abstract') or doc.get('content', '')
        return self.truncate_long_content(content)
    
    def truncate_long_content(self, content: str) -> str:
        if len(content) > 500:
            return content[:500] + "..."
        return content
    
    def build_medical_system_prompt(self, state: MedicalWorkflowState) -> str:
        base_prompt = self.get_base_medical_system_prompt()
        enhanced_prompt = self.add_query_type_guidance(base_prompt, state.query_type)
        specialty_prompt = self.add_specialty_context(enhanced_prompt, state.medical_specialty)
        patient_prompt = self.add_patient_context(specialty_prompt, state)
        final_prompt = self.add_diagnosis_treatment_context(patient_prompt, state)
        
        return final_prompt
    
    def generate_lora_response(self, prompt: str, specialty: str) -> Dict[str, Any]:
        try:
            result = self.lora_inference.generate_response(prompt, specialty)
            return {
                "response": result["response"],
                "model_used": result["model"],
                "adapter_used": result["adapter_used"]
            }
        except Exception as e:
            if self.fallback_to_openai:
                print(f"LoRA generation failed: {e}")
                print("Falling back to OpenAI API")
                return self.generate_llm_response(prompt)
            else:
                raise e
    
    def get_base_medical_system_prompt(self) -> str:
        return """You are a medical AI assistant providing evidence-based medical information to healthcare professionals.

IMPORTANT GUIDELINES:
1. Always base your responses on the provided medical literature
2. Clearly distinguish between established facts and clinical opinions
3. Acknowledge limitations and uncertainties in the evidence
4. Recommend consulting with healthcare professionals for diagnosis and treatment
5. Never provide definitive diagnoses - only suggest possibilities based on evidence
6. Include relevant caveats about the information provided

Format your response as follows:
1. Brief summary of the query
2. Analysis based on provided literature
3. Key findings and recommendations
4. Important caveats and limitations"""
    
    def add_query_type_guidance(self, system_prompt: str, query_type) -> str:
        if not query_type:
            return system_prompt
            
        guidance_map = self.get_query_type_guidance_mapping()
        if query_type.value in guidance_map:
            return system_prompt + f"\nSpecific guidance: {guidance_map[query_type.value]}"
        
        return system_prompt
    
    def get_query_type_guidance_mapping(self) -> Dict[str, str]:
        return {
            "diagnosis": "Focus on differential diagnosis possibilities and diagnostic criteria.",
            "treatment": "Emphasize treatment options, efficacy, and safety considerations.",
            "symptoms": "Describe symptom patterns and their clinical significance.",
            "medication": "Include dosing, contraindications, and drug interactions."
        }
    
    def add_specialty_context(self, system_prompt: str, specialty: str) -> str:
        if specialty and specialty != "general":
            return system_prompt + f"\nThis query relates to {specialty}. Consider specialty-specific factors."
        return system_prompt
    
    def add_patient_context(self, system_prompt: str, state: MedicalWorkflowState) -> str:
        if not hasattr(state, 'patient_history') or not state.patient_history:
            return system_prompt
        
        patient_context = "\n\nPATIENT CONTEXT:"
        
        if hasattr(state, 'patient_conditions') and state.patient_conditions:
            conditions = [cond.get('name', '') for cond in state.patient_conditions[:3]]
            patient_context += f"\nExisting conditions: {', '.join(conditions)}"
        
        if hasattr(state, 'patient_medications') and state.patient_medications:
            medications = [med.get('name', '') for med in state.patient_medications[:3]]
            patient_context += f"\nCurrent medications: {', '.join(medications)}"
        
        if hasattr(state, 'patient_risk_factors') and state.patient_risk_factors:
            high_risks = state.patient_risk_factors.get('high_risk_factors', [])
            if high_risks:
                patient_context += f"\nHigh risk factors: {', '.join(high_risks[:2])}"
        
        return system_prompt + patient_context
    
    def add_diagnosis_treatment_context(self, system_prompt: str, state: MedicalWorkflowState) -> str:
        context_additions = []
        
        if hasattr(state, 'differential_diagnoses') and state.differential_diagnoses:
            top_diagnoses = [dx.get('condition', '') for dx in state.differential_diagnoses[:3]]
            context_additions.append(f"Consider differential diagnoses: {', '.join(top_diagnoses)}")
        
        if hasattr(state, 'recommended_treatments') and state.recommended_treatments:
            treatments = [tx.get('treatment', '') for tx in state.recommended_treatments[:3]]
            context_additions.append(f"Evidence-based treatments available: {', '.join(treatments)}")
        
        if hasattr(state, 'red_flags') and state.red_flags:
            context_additions.append("CRITICAL: Red flag symptoms identified - emphasize urgent medical attention")
        
        if context_additions:
            return system_prompt + "\n\nCLINICAL CONTEXT:\n" + "\n".join(context_additions)
        
        return system_prompt
    
    def build_user_query_prompt(self, query: str, context: str) -> str:
        return f"""Medical Query: {query}

Relevant Medical Literature:
{context}

Please provide a comprehensive response based on the above literature. Include:
1. Analysis of the query based on the provided evidence
2. Key medical insights and recommendations
3. Any important caveats or limitations
4. Suggestions for further consultation if needed"""
    
    def generate_llm_response(self, prompt: str) -> Dict[str, Any]:
        return generate_medical_response_tool.invoke({
            "prompt": prompt,
            "model": self.model
        })
    
    def calculate_response_confidence(self, response: str, state: MedicalWorkflowState) -> float:
        return calculate_confidence_score_tool.invoke({
            "response": response,
            "documents": state.retrieved_documents,
            "document_scores": state.document_scores
        })
    
    def update_state_with_llm_results(self, state: MedicalWorkflowState, response_data: Dict[str, Any], confidence_score: float):
        state.llm_response = response_data["response"]
        state.confidence_score = confidence_score
        state.reasoning_steps = response_data.get("reasoning_steps", [])
        state.model_used = self.model
        state.current_state = WorkflowStateEnum.LLM_GENERATED
    
    def determine_next_workflow_node(self, state: MedicalWorkflowState):
        if self.config.get('workflow')['enable_caveats']:
            state.next_node = "caveat_checker"
        else:
            state.next_node = "output_formatter"
    
    def record_processing_duration(self, state: MedicalWorkflowState, start_time: float):
        processing_time = time.time() - start_time
        if not state.total_processing_time:
            state.total_processing_time = processing_time
    
    def get_node_name(self) -> str:
        return "llm_generator" 