import os
import json
from typing import Dict, List, Any
import pandas as pd
from datetime import datetime, timedelta
import random

from src.config.config import Config
from src.db.database_manager import DatabaseManager

class PatientDataCollector:
    def __init__(self):
        self.config = Config()
        self.db_manager = DatabaseManager()
        self.output_dir = self.config.get('training', {}).get('dataset_dir', 'data/training')
        
    def collect_patient_records_for_training(self) -> List[Dict[str, Any]]:
        synthetic_records = self.generate_synthetic_patient_records()
        anonymized_records = self.get_anonymized_patient_data()
        
        combined_records = synthetic_records + anonymized_records
        
        training_data = []
        for record in combined_records:
            training_examples = self.convert_patient_record_to_training_data(record)
            training_data.extend(training_examples)
            
        return training_data
        
    def generate_synthetic_patient_records(self) -> List[Dict[str, Any]]:
        records = []
        
        conditions = [
            {
                "condition": "Type 2 Diabetes Mellitus",
                "demographics": {"age_range": (45, 75), "common_gender": "both"},
                "symptoms": ["polyuria", "polydipsia", "fatigue", "blurred vision"],
                "history": ["family history of diabetes", "obesity", "sedentary lifestyle"],
                "treatments": ["metformin", "lifestyle modification", "glucose monitoring"],
                "outcomes": ["HbA1c improvement", "weight loss", "symptom resolution"]
            },
            {
                "condition": "Hypertension",
                "demographics": {"age_range": (35, 80), "common_gender": "both"},
                "symptoms": ["headache", "dizziness", "chest pain"],
                "history": ["family history", "high sodium diet", "stress"],
                "treatments": ["ACE inhibitors", "lifestyle changes", "sodium restriction"],
                "outcomes": ["blood pressure control", "reduced cardiovascular risk"]
            },
            {
                "condition": "Acute Myocardial Infarction",
                "demographics": {"age_range": (45, 80), "common_gender": "male"},
                "symptoms": ["chest pain", "shortness of breath", "diaphoresis", "nausea"],
                "history": ["smoking", "hypertension", "diabetes", "family history"],
                "treatments": ["aspirin", "statin", "beta-blocker", "cardiac catheterization"],
                "outcomes": ["symptom resolution", "cardiac function improvement"]
            }
        ]
        
        for condition_template in conditions:
            for _ in range(5):  # Reduced from 50 to 5
                record = self.generate_single_patient_record(condition_template)
                records.append(record)
                
        return records
        
    def generate_single_patient_record(self, template: Dict[str, Any]) -> Dict[str, Any]:
        age_min, age_max = template["demographics"]["age_range"]
        age = random.randint(age_min, age_max)
        gender = random.choice(["male", "female"])
        
        return {
            "patient_id": f"synthetic_{random.randint(10000, 99999)}",
            "demographics": {
                "age": age,
                "gender": gender
            },
            "chief_complaint": random.choice(template["symptoms"]),
            "present_illness": self.generate_present_illness(template),
            "medical_history": random.sample(template["history"], k=min(2, len(template["history"]))),
            "diagnosis": template["condition"],
            "treatment_plan": random.sample(template["treatments"], k=min(3, len(template["treatments"]))),
            "outcomes": random.sample(template["outcomes"], k=min(2, len(template["outcomes"]))),
            "visit_date": (datetime.now() - timedelta(days=random.randint(1, 365))).isoformat()
        }
        
    def generate_present_illness(self, template: Dict[str, Any]) -> str:
        symptoms = random.sample(template["symptoms"], k=min(3, len(template["symptoms"])))
        duration = random.choice(["2 days", "1 week", "3 weeks", "2 months"])
        severity = random.choice(["mild", "moderate", "severe"])
        
        return f"Patient presents with {severity} {', '.join(symptoms)} for {duration}."
        
    def get_anonymized_patient_data(self) -> List[Dict[str, Any]]:
        try:
            patients = self.db_manager.get_all_patients()
            anonymized = []
            
            for patient in patients:
                if patient.get('consent_for_research'):
                    anonymized_record = self.anonymize_patient_record(patient)
                    anonymized.append(anonymized_record)
                    
            return anonymized
        except Exception:
            return []
            
    def anonymize_patient_record(self, patient: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "patient_id": f"anon_{hash(patient.get('patient_id', '')) % 100000}",
            "demographics": {
                "age_group": self.get_age_group(patient.get('age', 0)),
                "gender": patient.get('gender', 'unknown')
            },
            "conditions": patient.get('medical_conditions', []),
            "medications": patient.get('current_medications', []),
            "visit_history": patient.get('visit_history', [])
        }
        
    def get_age_group(self, age: int) -> str:
        if age < 18:
            return "pediatric"
        elif age < 65:
            return "adult"
        else:
            return "elderly"
            
    def convert_patient_record_to_training_data(self, record: Dict[str, Any]) -> List[Dict[str, Any]]:
        training_examples = []
        
        diagnosis_example = {
            "instruction": "Based on the patient presentation, provide a differential diagnosis and recommended next steps.",
            "input": f"Patient: {record['demographics']['age']}-year-old {record['demographics']['gender']} presents with {record.get('chief_complaint', 'symptoms')}. History: {', '.join(record.get('medical_history', []))}. {record.get('present_illness', '')}",
            "output": f"Primary diagnosis: {record.get('diagnosis', 'Unknown')}. Recommended treatment: {', '.join(record.get('treatment_plan', []))}. Expected outcomes: {', '.join(record.get('outcomes', []))}.",
            "specialty": self.determine_specialty(record.get('diagnosis', '')),
            "source": "patient_records",
            "confidence": 0.9
        }
        training_examples.append(diagnosis_example)
        
        if record.get('treatment_plan'):
            treatment_example = {
                "instruction": "Recommend appropriate treatment for this patient based on their condition and history.",
                "input": f"Diagnosis: {record.get('diagnosis', 'Unknown')}. Patient: {record['demographics']['age']}-year-old {record['demographics']['gender']}. Medical history: {', '.join(record.get('medical_history', []))}.",
                "output": f"Recommended treatment plan: {', '.join(record.get('treatment_plan', []))}. Monitor for: {', '.join(record.get('outcomes', []))}.",
                "specialty": self.determine_specialty(record.get('diagnosis', '')),
                "source": "treatment_protocols",
                "confidence": 0.85
            }
            training_examples.append(treatment_example)
            
        return training_examples
        
    def determine_specialty(self, diagnosis: str) -> str:
        diagnosis_lower = diagnosis.lower()
        
        if any(term in diagnosis_lower for term in ["heart", "cardiac", "myocardial", "hypertension"]):
            return "cardiology"
        elif any(term in diagnosis_lower for term in ["diabetes", "thyroid", "hormone"]):
            return "endocrinology"
        elif any(term in diagnosis_lower for term in ["brain", "neurological", "seizure", "stroke"]):
            return "neurology"
        elif any(term in diagnosis_lower for term in ["cancer", "tumor", "malignant"]):
            return "oncology"
        else:
            return "general_medicine"
            
    def collect_treatment_protocols(self) -> List[Dict[str, Any]]:
        protocols = [
            {
                "protocol_name": "Acute Coronary Syndrome Management",
                "condition": "Acute Coronary Syndrome",
                "steps": [
                    "Immediate aspirin 325mg chewed",
                    "Obtain 12-lead ECG within 10 minutes",
                    "Administer oxygen if SpO2 <90%",
                    "Nitroglycerin for chest pain",
                    "Prepare for cardiac catheterization"
                ],
                "contraindications": ["Active bleeding", "Severe hypotension"],
                "monitoring": ["Vital signs q15min", "Cardiac enzymes", "ECG changes"]
            },
            {
                "protocol_name": "Diabetic Ketoacidosis Management",
                "condition": "Diabetic Ketoacidosis",
                "steps": [
                    "IV fluid resuscitation with normal saline",
                    "Insulin infusion 0.1 units/kg/hr",
                    "Monitor glucose hourly",
                    "Electrolyte replacement as needed",
                    "Identify and treat precipitating cause"
                ],
                "contraindications": ["Cerebral edema risk"],
                "monitoring": ["Blood glucose", "Ketones", "Electrolytes", "Mental status"]
            }
        ]
        
        training_data = []
        for protocol in protocols:
            training_example = {
                "instruction": "Provide the standard treatment protocol for this medical condition.",
                "input": f"Patient diagnosed with {protocol['condition']}. What is the standard management protocol?",
                "output": f"Treatment protocol: {'. '.join(protocol['steps'])}. Contraindications: {', '.join(protocol['contraindications'])}. Monitor: {', '.join(protocol['monitoring'])}.",
                "specialty": self.determine_specialty(protocol['condition']),
                "source": "treatment_protocols",
                "confidence": 0.95
            }
            training_data.append(training_example)
            
        return training_data 