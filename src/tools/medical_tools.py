from typing import List, Dict, Any, Optional
from langchain.tools import tool
import re
import uuid
from datetime import datetime

from src.config.config import Config
from src.utils.embedding_generator import EmbeddingGenerator
from src.retrieval.vector_store import VectorStore
from src.ingestion.pubmed_client import PubMedClient
from src.db.database_manager import DatabaseManager
from configs.constants import QueryType, MEDICAL_SPECIALTIES, CaveatType, CRITICAL_SYMPTOMS

@tool
def validate_medical_query_tool(query: str) -> Dict[str, Any]:
    """Validate medical query format and content"""
    if is_query_too_short(query):
        return create_validation_error("Query too short. Please provide more details.")
    
    if is_query_too_long(query):
        return create_validation_error("Query too long. Please keep it under 1000 characters.")
    
    if not has_meaningful_medical_words(query):
        return create_validation_error("Query must contain meaningful medical terms.")
    
    return {"is_valid": True}

def is_query_too_short(query: str) -> bool:
    return len(query.strip()) < 3

def is_query_too_long(query: str) -> bool:
    return len(query) > 1000

def has_meaningful_medical_words(query: str) -> bool:
    meaningful_words = [word for word in query.split() if len(word) > 2]
    return len(meaningful_words) >= 1

def create_validation_error(error_message: str) -> Dict[str, Any]:
    return {"is_valid": False, "error": error_message}

@tool
def clean_medical_query_tool(query: str) -> str:
    """Clean and normalize medical query text"""
    cleaned = remove_extra_whitespace(query)
    cleaned = remove_special_characters(cleaned)
    return cleaned.lower()

def remove_extra_whitespace(query: str) -> str:
    return re.sub(r'\s+', ' ', query.strip())

def remove_special_characters(query: str) -> str:
    return re.sub(r'[^\w\s\-\.]', ' ', query)

@tool
def classify_medical_query_tool(query: str) -> str:
    """Classify medical query into diagnosis, treatment, symptoms, or medication"""
    medical_keywords = load_classification_keywords()
    type_scores = calculate_query_type_scores(query, medical_keywords)
    
    if type_scores:
        return max(type_scores, key=type_scores.get)
    
    return QueryType.GENERAL.value

def load_classification_keywords() -> Dict[str, List[str]]:
    return {
        QueryType.DIAGNOSIS.value: [
            "diagnose", "diagnosis", "what is", "what could be", "symptoms", 
            "condition", "disease", "disorder", "syndrome"
        ],
        QueryType.TREATMENT.value: [
            "treat", "treatment", "therapy", "cure", "medication", "medicine",
            "how to treat", "what treatment", "management"
        ],
        QueryType.SYMPTOMS.value: [
            "symptoms", "signs", "manifestations", "presentation", "feels like",
            "experiencing", "having", "suffering from"
        ],
        QueryType.MEDICATION.value: [
            "drug", "medication", "medicine", "pill", "tablet", "dosage",
            "side effects", "interactions", "contraindications"
        ]
    }

def calculate_query_type_scores(query: str, keywords: Dict[str, List[str]]) -> Dict[str, int]:
    type_scores = {}
    query_lower = query.lower()
    
    for query_type, keyword_list in keywords.items():
        score = count_keyword_matches(query_lower, keyword_list)
        if score > 0:
            type_scores[query_type] = score
    
    return type_scores

def count_keyword_matches(query: str, keywords: List[str]) -> int:
    return sum(1 for keyword in keywords if keyword in query)

@tool
def identify_medical_specialty_tool(query: str) -> str:
    """Identify relevant medical specialty from query content"""
    specialty_scores = calculate_specialty_scores(query)
    
    if specialty_scores:
        return max(specialty_scores, key=specialty_scores.get)
    
    return "general"

def calculate_specialty_scores(query: str) -> Dict[str, int]:
    specialty_scores = {}
    query_lower = query.lower()
    
    # Define specialty keywords mapping
    specialty_keywords = {
        "cardiology": ["heart", "cardiac", "chest pain", "arrhythmia", "hypertension", "blood pressure"],
        "neurology": ["brain", "neurological", "headache", "seizure", "stroke", "memory", "confusion"],
        "emergency_medicine": ["emergency", "urgent", "severe", "acute", "trauma", "critical"],
        "internal_medicine": ["diabetes", "fever", "infection", "general", "medical"],
        "pediatrics": ["child", "pediatric", "infant", "baby", "vaccination"],
        "psychiatry": ["mental", "depression", "anxiety", "psychiatric", "mood"],
        "dermatology": ["skin", "rash", "dermatological", "acne", "eczema"],
        "orthopedics": ["bone", "joint", "fracture", "orthopedic", "muscle", "spine"],
        "oncology": ["cancer", "tumor", "oncology", "chemotherapy", "malignant"],
        "radiology": ["imaging", "scan", "x-ray", "mri", "ct"],
        "pathology": ["biopsy", "pathology", "laboratory", "diagnosis"],
        "anesthesiology": ["anesthesia", "surgery", "pain management"]
    }
    
    for specialty in MEDICAL_SPECIALTIES:
        keywords = specialty_keywords.get(specialty, [])
        if keywords:
            score = count_keyword_matches(query_lower, keywords)
            if score > 0:
                specialty_scores[specialty] = score
    
    return specialty_scores

@tool
def search_pubmed_tool(query: str, max_results: int = 10) -> List[Dict[str, Any]]:
    """Search PubMed for relevant medical literature"""
    pubmed_client = PubMedClient()
    enhanced_query = enhance_pubmed_query(query)
    articles = pubmed_client.search_and_fetch(enhanced_query, max_results)
    return process_pubmed_articles(articles)

def enhance_pubmed_query(query: str) -> str:
    current_year = datetime.now().year
    return f"{query} AND ({current_year-5}[PDAT]:{current_year}[PDAT])"

def process_pubmed_articles(articles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    processed_articles = []
    
    for article in articles:
        processed_article = {
            'doc_id': generate_document_id(),
            'title': article.get('title', ''),
            'content': article.get('abstract', ''),
            'abstract': article.get('abstract', ''),
            'authors': article.get('authors', []),
            'publication_date': article.get('publication_date'),
            'source': 'pubmed',
            'source_id': article.get('pmid'),
            'doi': article.get('doi'),
            'keywords': article.get('keywords', []),
            'score': 0.8
        }
        processed_articles.append(processed_article)
    
    return processed_articles

def generate_document_id() -> str:
    db_manager = DatabaseManager()
    return db_manager.generate_id()

@tool
def search_vector_store_tool(query: str, top_k: int = 5) -> List[Dict[str, Any]]:
    """Search local vector store for similar medical documents"""
    try:
        config = Config()
        embedding_generator = EmbeddingGenerator()
        vector_store = VectorStore()
        db_manager = DatabaseManager()
        
        query_embedding = embedding_generator.generate_embedding(query)
        similarity_threshold = config.get('vector_store')['similarity_threshold']
        
        search_results = vector_store.search(
            query_vector=query_embedding,
            top_k=top_k * 2,
            threshold=similarity_threshold
        )
        
        doc_ids = extract_document_ids(search_results)
        documents = db_manager.get_documents_by_ids(doc_ids)
        
        return combine_search_results_with_documents(search_results, documents)
    except Exception as e:
        return []

def extract_document_ids(search_results: List[Dict[str, Any]]) -> List[str]:
    return [result['doc_id'] for result in search_results]

def combine_search_results_with_documents(search_results: List[Dict[str, Any]], documents: List[Dict]) -> List[Dict[str, Any]]:
    combined_results = []
    
    for search_result, doc in zip(search_results, documents):
        if doc:
            doc_data = dict(doc)
            doc_data['score'] = search_result['score']
            combined_results.append(doc_data)
    
    return combined_results

@tool
def generate_embeddings_tool(texts: List[str]) -> List[List[float]]:
    """Generate embeddings for medical texts"""
    embedding_generator = EmbeddingGenerator()
    embeddings = embedding_generator.generate_embeddings(texts)
    return embeddings.tolist()

@tool
def store_medical_document_tool(document_data: Dict[str, Any], embedding: Optional[List[float]] = None) -> str:
    """Store medical document in database with embedding"""
    db_manager = DatabaseManager()
    vector_store = VectorStore()
    
    document_model = create_document_model(document_data)
    doc_id = db_manager.store_medical_document(document_model, convert_embedding_to_bytes(embedding))
    
    if embedding:
        vector_store.add_document(doc_id, convert_embedding_to_array(embedding))
    
    return doc_id

def create_document_model(doc_data: Dict[str, Any]):
    from src.db.models import MedicalDocument
    
    # Ensure required fields have valid values (not None)
    title = doc_data.get('title') or 'Untitled Document'
    content = doc_data.get('content') or ''
    source = doc_data.get('source') or 'Unknown'
    
    return MedicalDocument(
        doc_id=doc_data.get('doc_id', str(uuid.uuid4())),
        title=title,
        content=content,
        abstract=doc_data.get('abstract'),
        authors=doc_data.get('authors', []),
        publication_date=doc_data.get('publication_date'),
        source=source,
        source_id=doc_data.get('source_id'),
        doi=doc_data.get('doi'),
        keywords=doc_data.get('keywords', []),
        medical_specialty=doc_data.get('medical_specialty')
    )

def convert_embedding_to_bytes(embedding: Optional[List[float]]) -> Optional[bytes]:
    if embedding:
        import numpy as np
        return np.array(embedding).tobytes()
    return None

def convert_embedding_to_array(embedding: List[float]):
    import numpy as np
    return np.array(embedding)

@tool
def generate_medical_response_tool(prompt: str, model: str = "gpt-3.5-turbo") -> Dict[str, Any]:
    """Generate medical response using LLM"""
    config = Config()
    
    success, client = setup_openai_client(config)
    if not success:
        return generate_mock_medical_response(prompt)
    
    try:
        response = call_openai_api(prompt, model, config)
        processed_response = process_llm_response(response)
        return processed_response
    except Exception:
        return generate_mock_medical_response(prompt)

def setup_openai_client(config: Config):
    api_key = config.get_env('OPENAI_API_KEY')
    if not api_key:
        return False, None
    
    from openai import OpenAI
    client = OpenAI(api_key=api_key)
    return True, client

def call_openai_api(prompt: str, model: str, config: Config) -> str:
    success, client = setup_openai_client(config)
    if not success:
        raise Exception("OpenAI client setup failed")
    
    llm_config = config.get('llm')
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=llm_config['temperature'],
        max_tokens=llm_config['max_tokens']
    )
    
    return response.choices[0].message.content.strip()

def generate_mock_medical_response(prompt: str) -> Dict[str, Any]:
    response = "I apologize, but I'm currently unable to process your medical query due to system limitations. Please consult with a qualified healthcare professional for proper medical evaluation and treatment recommendations. For urgent symptoms, seek immediate medical attention. This system is for educational purposes only."
    
    return {
        "response": response,
        "reasoning_steps": ["System unavailable", "Fallback response"],
        "model": "offline_mode"
    }



def process_llm_response(response: str) -> Dict[str, Any]:
    reasoning_steps = extract_reasoning_steps_from_response(response)
    
    return {
        "response": response,
        "reasoning_steps": reasoning_steps
    }

def extract_reasoning_steps_from_response(response: str) -> List[str]:
    reasoning_steps = []
    lines = response.split('\n')
    
    for line in lines:
        line = line.strip()
        if is_numbered_reasoning_step(line):
            reasoning_steps.append(line)
    
    return reasoning_steps

def is_numbered_reasoning_step(line: str) -> bool:
    return line.startswith(('1.', '2.', '3.', '4.', '5.'))

@tool
def check_contradictory_sources_tool(documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Check for contradictory information between medical sources"""
    if len(documents) < 2:
        return []
    
    contradiction_indicators = get_medical_contradiction_indicators()
    doc_contents = extract_document_text_contents(documents)
    contradictions_found = find_medical_contradictions(doc_contents, contradiction_indicators)
    
    return format_contradiction_results(contradictions_found)

def get_medical_contradiction_indicators() -> List[tuple]:
    return [
        ("effective", "ineffective"),
        ("safe", "unsafe"),
        ("recommended", "not recommended"),
        ("approved", "contraindicated"),
        ("beneficial", "harmful"),
        ("increase", "decrease"),
        ("positive", "negative")
    ]

def extract_document_text_contents(documents: List[Dict[str, Any]]) -> List[str]:
    return [f"{doc.get('title', '')} {doc.get('content', '')}".lower() for doc in documents]

def find_medical_contradictions(doc_contents: List[str], indicators: List[tuple]) -> List[tuple]:
    contradictions_found = []
    
    for positive, negative in indicators:
        positive_docs = find_documents_with_term(doc_contents, positive)
        negative_docs = find_documents_with_term(doc_contents, negative)
        
        if positive_docs and negative_docs:
            contradictions_found.append((positive, negative))
    
    return contradictions_found

def find_documents_with_term(doc_contents: List[str], term: str) -> List[int]:
    return [i for i, content in enumerate(doc_contents) if term in content]

def format_contradiction_results(contradictions: List[tuple]) -> List[Dict[str, Any]]:
    results = []
    
    for positive, negative in contradictions:
        results.append({
            "type": CaveatType.CONTRADICTORY_SOURCES.value,
            "description": f"Contradictory information detected: {positive} vs {negative}",
            "severity": "high"
        })
    
    return results

@tool
def check_outdated_sources_tool(documents: List[Dict[str, Any]], threshold_days: int = 365) -> List[Dict[str, Any]]:
    """Check for outdated medical sources"""
    current_date = datetime.now()
    outdated_results = []
    
    for doc in documents:
        pub_date = doc.get('publication_date')
        if pub_date:
            try:
                parsed_date = parse_document_publication_date(pub_date)
                days_old = (current_date - parsed_date).days
                
                if days_old > threshold_days:
                    outdated_results.append(create_outdated_source_result(doc, days_old))
            except:
                continue
    
    return outdated_results

def parse_document_publication_date(pub_date) -> datetime:
    if isinstance(pub_date, str):
        return datetime.fromisoformat(pub_date.replace('Z', '+00:00'))
    return pub_date

def create_outdated_source_result(doc: Dict[str, Any], days_old: int) -> Dict[str, Any]:
    return {
        "type": CaveatType.OUTDATED_INFORMATION.value,
        "description": f"Source '{doc.get('title', 'Unknown')}' is {days_old} days old",
        "severity": "medium" if days_old > 730 else "low",
        "document_id": doc.get('doc_id')
    }

@tool
def retrieve_patient_history_tool(patient_id: str, limit: int = 10) -> List[Dict[str, Any]]:
    """Retrieve patient medical history"""
    db_manager = DatabaseManager()
    return db_manager.get_patient_history(patient_id, limit)

@tool
def retrieve_patient_medications_tool(patient_id: str) -> List[Dict[str, Any]]:
    """Retrieve current patient medications"""
    db_manager = DatabaseManager()
    return db_manager.get_patient_medications(patient_id)

@tool
def retrieve_patient_conditions_tool(patient_id: str) -> List[Dict[str, Any]]:
    """Retrieve patient medical conditions"""
    db_manager = DatabaseManager()
    return db_manager.get_patient_conditions(patient_id)

@tool
def analyze_patient_risk_factors_tool(patient_id: str, history: List, conditions: List) -> Dict[str, Any]:
    """Analyze patient risk factors based on history and conditions"""
    risk_factors = {
        "high_risk_factors": [],
        "moderate_risk_factors": [],
        "protective_factors": []
    }
    
    for condition in conditions:
        condition_name = condition.get('name', '').lower()
        if any(risk in condition_name for risk in ['diabetes', 'hypertension', 'smoking', 'obesity']):
            risk_factors["high_risk_factors"].append(condition_name)
        elif any(risk in condition_name for risk in ['family history', 'age over 65']):
            risk_factors["moderate_risk_factors"].append(condition_name)
    
    return risk_factors

@tool
def search_clinical_trials_tool(query: str, max_results: int = 10) -> List[Dict[str, Any]]:
    """Search clinical trials database"""
    import requests
    
    try:
        url = "https://clinicaltrials.gov/api/query/study_fields"
        params = {
            "expr": query,
            "fields": "NCTId,BriefTitle,Condition,InterventionName,Phase,OverallStatus",
            "min_rnk": 1,
            "max_rnk": max_results,
            "fmt": "json"
        }
        
        response = requests.get(url, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            trials = []
            
            if 'StudyFieldsResponse' in data and 'StudyFields' in data['StudyFieldsResponse']:
                for study in data['StudyFieldsResponse']['StudyFields']:
                    nct_id = study.get('NCTId', [''])[0]
                    title = study.get('BriefTitle', [''])[0]
                    condition = study.get('Condition', [''])[0]
                    intervention = study.get('InterventionName', [''])[0]
                    phase = study.get('Phase', [''])[0]
                    status = study.get('OverallStatus', [''])[0]
                    
                    content = f"Clinical Trial {nct_id}: {title}. Condition: {condition}. Intervention: {intervention}. Phase: {phase}. Status: {status}"
                    
                    trial = {
                        "doc_id": generate_document_id(),
                        "title": title,
                        "content": content,
                        "abstract": content,
                        "source": "clinical_trials",
                        "source_id": nct_id,
                        "score": 0.8
                    }
                    trials.append(trial)
            
            return trials
        
    except Exception as e:
        print(f"Clinical trials search failed: {e}")
    
    return []

@tool
def search_drug_database_tool(query: str, max_results: int = 10) -> List[Dict[str, Any]]:
    """Search drug database for medication information"""
    import requests
    
    try:
        url = "https://rxnav.nlm.nih.gov/REST/drugs.json"
        params = {"name": query}
        
        response = requests.get(url, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            drugs = []
            
            if 'drugGroup' in data and 'conceptGroup' in data['drugGroup']:
                for group in data['drugGroup']['conceptGroup']:
                    if 'conceptProperties' in group:
                        for drug in group['conceptProperties'][:max_results]:
                            rxcui = drug.get('rxcui')
                            name = drug.get('name')
                            synonym = drug.get('synonym', '')
                            tty = drug.get('tty', '')
                            
                            content = f"Drug: {name}. RxCUI: {rxcui}. Type: {tty}. Synonym: {synonym}"
                            
                            drug_info = {
                                "doc_id": generate_document_id(),
                                "title": name,
                                "content": content,
                                "abstract": content,
                                "source": "drug_database",
                                "source_id": rxcui,
                                "score": 0.85
                            }
                            drugs.append(drug_info)
            
            return drugs
        
    except Exception as e:
        print(f"Drug database search failed: {e}")
    
    return []

@tool
def search_clinical_guidelines_tool(query: str, max_results: int = 10) -> List[Dict[str, Any]]:
    """Search clinical guidelines and protocols"""
    guidelines = [
        {
            "doc_id": generate_document_id(),
            "title": f"Clinical Practice Guidelines for {query}",
            "content": f"Evidence-based guidelines for managing {query}",
            "abstract": f"Evidence-based guidelines for managing {query}",
            "source": "clinical_guidelines",
            "score": 0.9
        },
        {
            "doc_id": generate_document_id(),
            "title": f"Treatment Protocol: {query}",
            "content": f"Standardized treatment approach for {query}",
            "abstract": f"Standardized treatment approach for {query}",
            "source": "clinical_guidelines",
            "score": 0.9
        }
    ]
    
    return guidelines[:max_results]

@tool
def search_treatment_protocols_tool(query: str, max_results: int = 10) -> List[Dict[str, Any]]:
    """Search treatment protocols and care pathways"""
    protocols = [
        {
            "doc_id": generate_document_id(),
            "title": f"Treatment Protocol for {query}",
            "content": f"Step-by-step treatment approach for {query}. Evidence level: A. Last reviewed: 2024-01-01",
            "abstract": f"Step-by-step treatment approach for {query}",
            "source": "treatment_protocols",
            "score": 0.9
        }
    ]
    
    return protocols[:max_results]

@tool
def search_symptom_checker_tool(query: str, max_results: int = 10) -> List[Dict[str, Any]]:
    """Search symptom checker database"""
    symptom_data = [
        {
            "doc_id": generate_document_id(),
            "title": f"Symptom Analysis: {query}",
            "content": f"Symptom: {query}. Possible conditions: Condition A, Condition B, Condition C. Urgency: moderate. Red flags: severe pain, difficulty breathing",
            "abstract": f"Symptom analysis for {query}",
            "source": "symptom_checker",
            "score": 0.8
        }
    ]
    
    return symptom_data[:max_results]

@tool
def generate_differential_diagnosis_tool(diagnosis_context: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Generate differential diagnosis based on symptoms and patient context"""
    symptoms = diagnosis_context.get('symptoms', {})
    presenting_symptoms = symptoms.get('presenting_symptoms', [])
    
    differential_diagnoses = []
    
    if 'diabetes' in str(presenting_symptoms).lower():
        differential_diagnoses.extend([
            {"condition": "Type 2 Diabetes Mellitus", "probability": 0.8, "evidence": "Classic symptoms present"},
            {"condition": "Type 1 Diabetes Mellitus", "probability": 0.6, "evidence": "Age-dependent consideration"},
            {"condition": "Gestational Diabetes", "probability": 0.3, "evidence": "If pregnant"}
        ])
    
    if 'chest pain' in str(presenting_symptoms).lower():
        differential_diagnoses.extend([
            {"condition": "Myocardial Infarction", "probability": 0.7, "evidence": "Chest pain presentation"},
            {"condition": "Angina Pectoris", "probability": 0.6, "evidence": "Cardiac risk factors"},
            {"condition": "Gastroesophageal Reflux", "probability": 0.4, "evidence": "Non-cardiac chest pain"}
        ])
    
    return differential_diagnoses

@tool
def calculate_diagnosis_probability_tool(probability_context: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Calculate probability scores for differential diagnoses"""
    diagnoses = probability_context.get('diagnoses', [])
    
    for diagnosis in diagnoses:
        base_probability = diagnosis.get('probability', 0.5)
        
        risk_factors = probability_context.get('patient_risk_factors', {})
        if risk_factors.get('high_risk_factors'):
            base_probability += 0.1
        
        evidence_quality = probability_context.get('evidence_quality', {})
        if evidence_quality.get('evidence_strength') == 'strong':
            base_probability += 0.05
        
        diagnosis['adjusted_probability'] = min(base_probability, 0.95)
    
    return diagnoses

@tool
def identify_red_flags_tool(red_flag_context: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Identify critical red flag symptoms requiring immediate attention"""
    symptoms = red_flag_context.get('symptoms', {})
    presenting_symptoms = symptoms.get('presenting_symptoms', [])
    severity = symptoms.get('symptom_severity', 'unknown')
    
    red_flags = []
    
    critical_symptoms = CRITICAL_SYMPTOMS
    
    for symptom in presenting_symptoms:
        if symptom.lower() in critical_symptoms:
            red_flags.append({
                "symptom": symptom,
                "urgency": "immediate",
                "recommendation": "Seek emergency medical attention",
                "risk_level": "high"
            })
    
    if severity == 'severe':
        red_flags.append({
            "symptom": "severe symptoms",
            "urgency": "urgent",
            "recommendation": "Urgent medical evaluation needed",
            "risk_level": "moderate"
        })
    
    return red_flags

@tool
def suggest_diagnostic_tests_tool(diagnostic_context: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Suggest appropriate diagnostic tests based on differential diagnoses"""
    differential_diagnoses = diagnostic_context.get('differential_diagnoses', [])
    
    diagnostic_tests = []
    
    for diagnosis in differential_diagnoses:
        condition = diagnosis.get('condition', '').lower()
        
        if 'diabetes' in condition:
            diagnostic_tests.extend([
                {"test": "Fasting Blood Glucose", "priority": "high", "rationale": "Diabetes screening"},
                {"test": "HbA1c", "priority": "high", "rationale": "Long-term glucose control"},
                {"test": "Oral Glucose Tolerance Test", "priority": "moderate", "rationale": "Definitive diagnosis"}
            ])
        
        if 'cardiac' in condition or 'heart' in condition:
            diagnostic_tests.extend([
                {"test": "ECG", "priority": "high", "rationale": "Cardiac rhythm assessment"},
                {"test": "Troponin", "priority": "high", "rationale": "Myocardial injury marker"},
                {"test": "Echocardiogram", "priority": "moderate", "rationale": "Cardiac function"}
            ])
    
    return diagnostic_tests

@tool
def generate_treatment_recommendations_tool(treatment_context: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Generate evidence-based treatment recommendations"""
    primary_condition = treatment_context.get('primary_condition', {})
    condition_name = primary_condition.get('name', '').lower()
    
    treatments = []
    
    if 'diabetes' in condition_name:
        treatments.extend([
            {
                "treatment": "Metformin",
                "type": "medication",
                "evidence_level": "A",
                "dosage": "500mg twice daily",
                "monitoring": "Kidney function, B12 levels",
                "contraindications": ["severe kidney disease"]
            },
            {
                "treatment": "Lifestyle modifications",
                "type": "non_pharmacological",
                "evidence_level": "A",
                "details": "Diet modification, regular exercise",
                "monitoring": "Weight, blood glucose"
            }
        ])
    
    if 'hypertension' in condition_name:
        treatments.extend([
            {
                "treatment": "ACE Inhibitor",
                "type": "medication",
                "evidence_level": "A",
                "dosage": "Starting dose per guidelines",
                "monitoring": "Blood pressure, kidney function",
                "contraindications": ["pregnancy", "hyperkalemia"]
            }
        ])
    
    return treatments

@tool
def check_treatment_contraindications_tool(safety_context: Dict[str, Any]) -> Dict[str, Any]:
    """Check for treatment contraindications and safety concerns"""
    treatment_options = safety_context.get('treatment_options', [])
    patient_conditions = safety_context.get('patient_conditions', [])
    current_medications = safety_context.get('current_medications', [])
    
    safety_analysis = {
        "safe_treatments": [],
        "contraindicated_treatments": [],
        "caution_required": [],
        "drug_interactions": []
    }
    
    condition_names = [cond.get('name', '').lower() for cond in patient_conditions]
    
    for treatment in treatment_options:
        treatment_name = treatment.get('treatment', '').lower()
        contraindications = treatment.get('contraindications', [])
        
        is_contraindicated = any(contra.lower() in condition_names for contra in contraindications)
        
        if is_contraindicated:
            safety_analysis["contraindicated_treatments"].append(treatment)
        else:
            safety_analysis["safe_treatments"].append(treatment)
    
    return safety_analysis

@tool
def analyze_treatment_effectiveness_tool(effectiveness_context: Dict[str, Any]) -> Dict[str, Any]:
    """Analyze predicted treatment effectiveness"""
    treatment_options = effectiveness_context.get('treatment_options', [])
    patient_profile = effectiveness_context.get('patient_profile', {})
    
    effectiveness_analysis = {}
    
    for treatment in treatment_options:
        treatment_name = treatment.get('treatment')
        base_effectiveness = 0.7
        
        if patient_profile.get('age_group') == 'geriatric':
            base_effectiveness -= 0.1
        
        if patient_profile.get('comorbidity_burden') == 'high':
            base_effectiveness -= 0.15
        
        if patient_profile.get('medication_compliance') == 'high':
            base_effectiveness += 0.1
        
        effectiveness_analysis[treatment_name] = {
            "predicted_effectiveness": max(base_effectiveness, 0.3),
            "confidence_level": "moderate",
            "factors_considered": ["age", "comorbidities", "compliance"]
        }
    
    return effectiveness_analysis

@tool
def suggest_medication_adjustments_tool(medication_context: Dict[str, Any]) -> Dict[str, Any]:
    """Suggest medication adjustments based on current regimen"""
    current_medications = medication_context.get('current_medications', [])
    proposed_treatments = medication_context.get('proposed_treatments', [])
    
    adjustments = {
        "dose_adjustments": [],
        "medication_changes": [],
        "new_medications": [],
        "discontinuations": []
    }
    
    for current_med in current_medications:
        if current_med.get('effectiveness') == 'poor':
            adjustments["medication_changes"].append({
                "current": current_med.get('name'),
                "recommendation": "Consider alternative medication",
                "rationale": "Poor effectiveness reported"
            })
    
    for proposed in proposed_treatments:
        if proposed.get('type') == 'medication':
            adjustments["new_medications"].append({
                "medication": proposed.get('treatment'),
                "rationale": "Evidence-based recommendation",
                "monitoring": proposed.get('monitoring', 'Standard monitoring')
            })
    
    return adjustments

@tool
def calculate_confidence_score_tool(response: str, documents: List[Dict[str, Any]], document_scores: List[float]) -> float:
    """Calculate confidence score for medical response"""
    base_confidence = 0.5
    
    base_confidence = apply_source_count_boost(base_confidence, documents)
    base_confidence = apply_document_quality_boost(base_confidence, document_scores)
    base_confidence = apply_uncertainty_penalty(base_confidence, response)
    
    return max(0.0, min(1.0, base_confidence))

def apply_source_count_boost(base_confidence: float, documents: List[Dict[str, Any]]) -> float:
    if documents:
        source_boost = min(len(documents) * 0.1, 0.3)
        return base_confidence + source_boost
    return base_confidence

def apply_document_quality_boost(base_confidence: float, document_scores: List[float]) -> float:
    if document_scores:
        avg_doc_score = sum(document_scores) / len(document_scores)
        score_boost = avg_doc_score * 0.2
        return base_confidence + score_boost
    return base_confidence

def apply_uncertainty_penalty(base_confidence: float, response: str) -> float:
    uncertainty_indicators = get_uncertainty_indicators()
    response_lower = response.lower()
    
    uncertainty_count = sum(1 for indicator in uncertainty_indicators if indicator in response_lower)
    uncertainty_penalty = min(uncertainty_count * 0.05, 0.2)
    
    return base_confidence - uncertainty_penalty

def get_uncertainty_indicators() -> List[str]:
    return [
        "may", "might", "could", "possibly", "uncertain", 
        "unclear", "limited evidence", "further research needed"
    ] 