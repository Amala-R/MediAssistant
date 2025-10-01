from typing import List, Dict, Any
from src.workflow.state import MedicalWorkflowState
from src.config.config import Config
from src.tools.medical_tools import (
    search_pubmed_tool,
    search_clinical_trials_tool,
    search_drug_database_tool,
    search_clinical_guidelines_tool,
    search_treatment_protocols_tool,
    search_symptom_checker_tool,
    search_vector_store_tool,
    generate_embeddings_tool,
    store_medical_document_tool
)
from configs.constants import WorkflowState as WorkflowStateEnum, DEFAULT_TOP_K

class MultiSourceRetrievalNode:
    def __init__(self):
        self.config = Config()
    
    def execute(self, state: MedicalWorkflowState) -> MedicalWorkflowState:
        try:
            retrieval_strategy = self.determine_retrieval_strategy(state)
            search_queries = self.build_context_aware_queries(state)
            retrieval_results = self.perform_multi_source_retrieval(search_queries, retrieval_strategy)
            processed_results = self.process_and_rank_results(retrieval_results, state)
            self.update_state_with_results(state, processed_results)
            self.set_next_workflow_step(state)
            return state
            
        except Exception as e:
            print(f"Multi-source retrieval error: {str(e)}")
            import traceback
            traceback.print_exc()
            state.add_error(f"Multi-source retrieval failed: {str(e)}")
            state.should_continue = False
            return state
    
    def determine_retrieval_strategy(self, state: MedicalWorkflowState) -> Dict[str, bool]:
        strategy = self.get_default_strategy()
        
        if self.requires_diagnosis_sources(state):
            strategy.update(self.get_diagnosis_sources())
        
        if self.requires_treatment_sources(state):
            strategy.update(self.get_treatment_sources())
        
        if self.requires_medication_sources(state):
            strategy.update(self.get_medication_sources())
        
        return strategy
    
    def get_default_strategy(self) -> Dict[str, bool]:
        return self.config.get('retrieval_strategy')['default_sources']
    
    def requires_diagnosis_sources(self, state: MedicalWorkflowState) -> bool:
        return hasattr(state, 'requires_diagnosis_assistance') and state.requires_diagnosis_assistance
    
    def requires_treatment_sources(self, state: MedicalWorkflowState) -> bool:
        return hasattr(state, 'requires_treatment_recommendations') and state.requires_treatment_recommendations
    
    def requires_medication_sources(self, state: MedicalWorkflowState) -> bool:
        return hasattr(state, 'requires_medication_analysis') and state.requires_medication_analysis
    
    def get_diagnosis_sources(self) -> Dict[str, bool]:
        return self.config.get('retrieval_strategy')['diagnosis_sources']
    
    def get_treatment_sources(self) -> Dict[str, bool]:
        return self.config.get('retrieval_strategy')['treatment_sources']
    
    def get_medication_sources(self) -> Dict[str, bool]:
        return self.config.get('retrieval_strategy')['medication_sources']
    
    def build_context_aware_queries(self, state: MedicalWorkflowState) -> Dict[str, str]:
        base_query = state.processed_query or state.original_query
        
        queries = {
            "general": self.enhance_general_query(base_query, state),
            "diagnosis": self.build_diagnosis_query(base_query, state),
            "treatment": self.build_treatment_query(base_query, state),
            "medication": self.build_medication_query(base_query, state)
        }
        
        return queries
    
    def enhance_general_query(self, query: str, state: MedicalWorkflowState) -> str:
        enhanced_parts = [query]
        
        if state.medical_specialty and state.medical_specialty != "general":
            enhanced_parts.append(state.medical_specialty)
        
        if hasattr(state, 'patient_conditions') and state.patient_conditions:
            conditions = [cond.get('name', '') for cond in state.patient_conditions[:3]]
            enhanced_parts.extend(conditions)
        
        return " ".join(filter(None, enhanced_parts))
    
    def build_diagnosis_query(self, query: str, state: MedicalWorkflowState) -> str:
        diagnosis_parts = [query, "diagnosis", "differential diagnosis"]
        
        if hasattr(state, 'differential_diagnosis_context') and state.differential_diagnosis_context:
            context = state.differential_diagnosis_context
            if context.get('existing_conditions'):
                conditions = [cond.get('name', '') for cond in context['existing_conditions'][:2]]
                diagnosis_parts.extend(conditions)
            
            if context.get('risk_factors'):
                risk_factors = context['risk_factors'].get('high_risk_factors', [])[:2]
                diagnosis_parts.extend(risk_factors)
        
        return " ".join(filter(None, diagnosis_parts))
    
    def build_treatment_query(self, query: str, state: MedicalWorkflowState) -> str:
        treatment_parts = [query, "treatment", "therapy", "management"]
        
        if hasattr(state, 'treatment_context') and state.treatment_context:
            context = state.treatment_context
            if context.get('current_medications'):
                meds = [med.get('name', '') for med in context['current_medications'][:2]]
                treatment_parts.extend(meds)
            
            if context.get('contraindications'):
                treatment_parts.append("contraindications")
        
        return " ".join(filter(None, treatment_parts))
    
    def build_medication_query(self, query: str, state: MedicalWorkflowState) -> str:
        medication_parts = [query, "medication", "drug", "pharmacology"]
        
        if hasattr(state, 'medication_context') and state.medication_context:
            context = state.medication_context
            if context.get('current_medications'):
                meds = [med.get('name', '') for med in context['current_medications'][:3]]
                medication_parts.extend(meds)
            
            if context.get('drug_interactions'):
                medication_parts.append("drug interactions")
        
        return " ".join(filter(None, medication_parts))
    
    def perform_multi_source_retrieval(self, queries: Dict[str, str], strategy: Dict[str, bool]) -> Dict[str, List[Dict[str, Any]]]:
        results = {}
        
        if strategy["pubmed_research"]:
            results["pubmed"] = self.search_pubmed_literature(queries["general"])
        
        if strategy["clinical_trials"]:
            results["clinical_trials"] = self.search_clinical_trials(queries["treatment"])
        
        if strategy["drug_database"]:
            results["drug_database"] = self.search_drug_information(queries["medication"])
        
        if strategy["clinical_guidelines"]:
            results["clinical_guidelines"] = self.search_clinical_guidelines(queries["diagnosis"])
        
        if strategy["treatment_protocols"]:
            results["treatment_protocols"] = self.search_treatment_protocols(queries["treatment"])
        
        if strategy["symptom_checker"]:
            results["symptom_checker"] = self.search_symptom_database(queries["diagnosis"])
        
        results["vector_store"] = self.search_existing_knowledge(queries["general"])
        
        return results
    
    def search_pubmed_literature(self, query: str) -> List[Dict[str, Any]]:
        return search_pubmed_tool.invoke({
            "query": query,
            "max_results": DEFAULT_TOP_K
        })
    
    def search_clinical_trials(self, query: str) -> List[Dict[str, Any]]:
        return search_clinical_trials_tool.invoke({
            "query": query,
            "max_results": DEFAULT_TOP_K
        })
    
    def search_drug_information(self, query: str) -> List[Dict[str, Any]]:
        return search_drug_database_tool.invoke({
            "query": query,
            "max_results": DEFAULT_TOP_K
        })
    
    def search_clinical_guidelines(self, query: str) -> List[Dict[str, Any]]:
        return search_clinical_guidelines_tool.invoke({
            "query": query,
            "max_results": DEFAULT_TOP_K
        })
    
    def search_treatment_protocols(self, query: str) -> List[Dict[str, Any]]:
        return search_treatment_protocols_tool.invoke({
            "query": query,
            "max_results": DEFAULT_TOP_K
        })
    
    def search_symptom_database(self, query: str) -> List[Dict[str, Any]]:
        return search_symptom_checker_tool.invoke({
            "query": query,
            "max_results": DEFAULT_TOP_K
        })
    
    def search_existing_knowledge(self, query: str) -> List[Dict[str, Any]]:
        return search_vector_store_tool.invoke({
            "query": query,
            "top_k": DEFAULT_TOP_K
        })
    
    def process_and_rank_results(self, retrieval_results: Dict[str, List[Dict[str, Any]]], state: MedicalWorkflowState) -> List[Dict[str, Any]]:
        all_results = []
        
        for source_type, documents in retrieval_results.items():
            for doc in documents:
                doc["source_type"] = source_type
                doc["relevance_weight"] = self.calculate_source_weight(source_type, state)
                all_results.append(doc)
        
        ranked_results = self.rank_by_relevance_and_context(all_results, state)
        self.store_new_documents(ranked_results)
        
        return ranked_results[:DEFAULT_TOP_K * 2]
    
    def calculate_source_weight(self, source_type: str, state: MedicalWorkflowState) -> float:
        base_weight = self.get_base_source_weight(source_type)
        bonus_weight = self.calculate_context_bonus_weight(source_type, state)
        
        return min(base_weight + bonus_weight, 1.0)
    
    def get_base_source_weight(self, source_type: str) -> float:
        weights = self.config.get('source_weights')
        return weights.get(source_type, 0.5)
    
    def calculate_context_bonus_weight(self, source_type: str, state: MedicalWorkflowState) -> float:
        bonus = 0.0
        diagnosis_bonus = self.config.get('source_weights')['diagnosis_bonus']
        treatment_bonus = self.config.get('source_weights')['treatment_bonus']
        
        if self.requires_diagnosis_sources(state):
            if source_type in ["clinical_guidelines", "symptom_checker"]:
                bonus += diagnosis_bonus
        
        if self.requires_treatment_sources(state):
            if source_type in ["treatment_protocols", "clinical_trials"]:
                bonus += treatment_bonus
        
        return bonus
    
    def rank_by_relevance_and_context(self, results: List[Dict[str, Any]], state: MedicalWorkflowState) -> List[Dict[str, Any]]:
        for result in results:
            relevance_score = result.get("relevance_score", 0.5)
            context_bonus = self.calculate_context_bonus(result, state)
            source_weight = result.get("relevance_weight", 0.5)
            
            result["final_score"] = (relevance_score * 0.4) + (context_bonus * 0.3) + (source_weight * 0.3)
        
        return sorted(results, key=lambda x: x.get("final_score", 0), reverse=True)
    
    def calculate_context_bonus(self, result: Dict[str, Any], state: MedicalWorkflowState) -> float:
        bonus = 0.0
        
        if hasattr(state, 'patient_conditions') and state.patient_conditions:
            condition_names = [cond.get('name', '').lower() for cond in state.patient_conditions]
            result_text = (result.get('title', '') + ' ' + result.get('abstract', '')).lower()
            
            for condition in condition_names:
                if condition and condition in result_text:
                    bonus += 0.2
        
        if hasattr(state, 'patient_medications') and state.patient_medications:
            med_names = [med.get('name', '').lower() for med in state.patient_medications]
            result_text = (result.get('title', '') + ' ' + result.get('abstract', '')).lower()
            
            for med in med_names:
                if med and med in result_text:
                    bonus += 0.15
        
        return min(bonus, 0.5)
    
    def store_new_documents(self, results: List[Dict[str, Any]]):
        new_documents = [doc for doc in results if doc.get("source_type") != "vector_store"]
        
        if not new_documents:
            return
        
        texts_for_embedding = self.extract_texts_for_embedding(new_documents)
        embeddings = generate_embeddings_tool.invoke({"texts": texts_for_embedding})
        
        for doc, embedding in zip(new_documents, embeddings):
            store_medical_document_tool.invoke({
                "document_data": doc,
                "embedding": embedding
            })
    
    def extract_texts_for_embedding(self, documents: List[Dict[str, Any]]) -> List[str]:
        return [f"{doc.get('title', '')} {doc.get('abstract', '')} {doc.get('content', '')}" 
                for doc in documents]
    
    def update_state_with_results(self, state: MedicalWorkflowState, results: List[Dict[str, Any]]):
        self.set_document_data(state, results)
        self.set_source_metadata(state, results)
    
    def set_document_data(self, state: MedicalWorkflowState, results: List[Dict[str, Any]]):
        state.retrieved_documents = results
        state.document_scores = [doc.get("final_score", 0.0) for doc in results]
        state.total_documents_found = len(results)
    
    def set_source_metadata(self, state: MedicalWorkflowState, results: List[Dict[str, Any]]):
        state.retrieval_sources = self.categorize_sources(results)
        state.evidence_quality = self.assess_evidence_quality(results)
    
    def categorize_sources(self, results: List[Dict[str, Any]]) -> Dict[str, int]:
        source_counts = {}
        for doc in results:
            source_type = doc.get("source_type", "unknown")
            source_counts[source_type] = source_counts.get(source_type, 0) + 1
        return source_counts
    
    def assess_evidence_quality(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        high_quality_sources = ["clinical_guidelines", "treatment_protocols", "pubmed"]
        high_quality_count = sum(1 for doc in results if doc.get("source_type") in high_quality_sources)
        
        return {
            "total_sources": len(results),
            "high_quality_sources": high_quality_count,
            "evidence_strength": "strong" if high_quality_count >= 3 else "moderate" if high_quality_count >= 1 else "limited"
        }
    
    def set_next_workflow_step(self, state: MedicalWorkflowState):
        state.current_state = WorkflowStateEnum.DOCUMENTS_RETRIEVED
        state.next_node = self.determine_next_node(state)
    
    def determine_next_node(self, state: MedicalWorkflowState) -> str:
        if self.requires_diagnosis_sources(state):
            return "diagnosis_assistant"
        elif self.requires_treatment_sources(state):
            return "treatment_recommender"
        else:
            return "llm_generator"
    
    def get_node_name(self) -> str:
        return "multi_source_retrieval" 