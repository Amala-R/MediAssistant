from enum import Enum
from typing import Dict, List

class WorkflowState(Enum):
    INITIALIZED = "initialized"
    QUERY_ANALYZED = "query_analyzed"
    PATIENT_CONTEXT_LOADED = "patient_context_loaded"
    DOCUMENTS_RETRIEVED = "documents_retrieved"
    LLM_GENERATED = "llm_generated"
    CAVEATS_CHECKED = "caveats_checked"
    OUTPUT_FORMATTED = "output_formatted"
    COMPLETED = "completed"
    ERROR = "error"

class NodeType(Enum):
    QUERY_ANALYZER = "query_analyzer"
    RETRIEVAL = "retrieval"
    LLM_GENERATOR = "llm_generator"
    CAVEAT_CHECKER = "caveat_checker"
    OUTPUT_FORMATTER = "output_formatter"

class SourceType(Enum):
    PUBMED = "pubmed"
    CLINICAL_TRIALS = "clinical_trials"
    MEDICAL_GUIDELINES = "medical_guidelines"

class CaveatType(Enum):
    OUTDATED_SOURCE = "outdated_source"
    CONTRADICTORY_SOURCES = "contradictory_sources"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    LOW_CONFIDENCE = "low_confidence"
    REQUIRES_HUMAN_REVIEW = "requires_human_review"

class QueryType(Enum):
    DIAGNOSIS = "diagnosis"
    TREATMENT = "treatment"
    SYMPTOMS = "symptoms"
    MEDICATION = "medication"
    GENERAL = "general"

# Medical specialties for query routing
MEDICAL_SPECIALTIES = [
    "cardiology", "neurology", "oncology", "emergency_medicine",
    "internal_medicine", "pediatrics", "psychiatry", "dermatology",
    "orthopedics", "radiology", "pathology", "anesthesiology"
]

SYMPTOM_KEYWORDS = [
    "pain", "ache", "fever", "nausea", "vomiting", "diarrhea", "constipation",
    "headache", "dizziness", "fatigue", "weakness", "shortness of breath",
    "chest pain", "abdominal pain", "back pain", "joint pain", "swelling",
    "rash", "itching", "cough", "sore throat", "runny nose", "congestion"
]

CRITICAL_SYMPTOMS = [
    "chest_pain", "difficulty_breathing", "severe_headache",
    "loss_of_consciousness", "severe_bleeding", "stroke_symptoms"
]

SEVERITY_INDICATORS = {
    "severe": ["severe", "excruciating", "unbearable", "emergency", "urgent"],
    "moderate": ["moderate", "significant", "concerning", "troublesome"],
    "mild": ["mild", "slight", "minor", "occasional"]
}

# System limits
MAX_QUERY_LENGTH = 1000
MAX_DOCUMENT_LENGTH = 5000
MIN_CONFIDENCE_SCORE = 0.5
DEFAULT_TOP_K = 10
DEFAULT_SIMILARITY_THRESHOLD = 0.7

LORA_CONFIG = {
    "r": 16,
    "lora_alpha": 32,
    "target_modules": ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    "lora_dropout": 0.1,
    "bias": "none",
    "task_type": "CAUSAL_LM"
}

MEDICAL_DATASETS = {
    "MEDQA": "medical_qa",
    "PUBMEDQA": "pubmed_qa", 
    "MEDMCQA": "medical_mcqa",
    "CLINICAL_NOTES": "clinical_notes",
    "TREATMENT_OUTCOMES": "treatment_outcomes"
}

TRAINING_CONFIG = {
    "batch_size": 1,
    "learning_rate": 2e-4,
    "num_epochs": 1,
    "warmup_steps": 50,
    "max_length": 1024,
    "gradient_accumulation_steps": 2
}

BASE_MODELS = {
    "mistral": "mistralai/Mistral-7B-Instruct-v0.2",
    "llama2": "meta-llama/Llama-2-7b-chat-hf",
    "meditron": "epfl-llm/meditron-7b",
    "phi2": "microsoft/phi-2",
    "tinyllama": "TinyLlama/TinyLlama-1.1B-Chat-v1.0",
    "distilgpt2": "distilgpt2"
} 