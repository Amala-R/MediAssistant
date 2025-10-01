#!/usr/bin/env python3

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent / "src"))

import requests
import json
import uuid
import random
from typing import List, Dict, Any

from src.db.database_manager import DatabaseManager
from src.db.models import PatientData, MedicalQuery, QueryResponse

class PatientDataPopulator:
    def __init__(self):
        self.db_manager = DatabaseManager()
        self.templates = self._load_templates()
        
    def _load_templates(self) -> Dict[str, Any]:
        with open('data/patient_templates.json', 'r') as f:
            return json.load(f)
    
    def populate_database(self):
        self._clear_existing_data()
        patients = self._get_patients_from_api() or self._create_mock_patients()
        self._save_patients(patients)
        self._add_medical_history()
        return len(patients)
    
    def _clear_existing_data(self):
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                tables = ['medical_history', 'query_responses', 'medical_queries', 'patients']
                for table in tables:
                    cursor.execute(f'DELETE FROM {table}')
                conn.commit()
        except Exception:
            pass
    
    def _get_patients_from_api(self) -> List[PatientData]:
        try:
            response = requests.get('https://jsonplaceholder.typicode.com/users')
            users = response.json()
            return [self._convert_user_to_patient(user) for user in users[:5]]
        except Exception:
            return None
    
    def _convert_user_to_patient(self, user: Dict) -> PatientData:
        age = random.randint(25, 75)
        gender = random.choice(['male', 'female'])
        conditions = self._generate_conditions_by_age(age)
        
        return PatientData(
            patient_id=f"P{user['id']:03d}",
            age=age,
            gender=gender,
            medical_conditions=conditions,
            medications=self._get_medications_for_conditions(conditions),
            allergies=self._get_random_allergies()
        )
    
    def _create_mock_patients(self) -> List[PatientData]:
        return [PatientData(**patient) for patient in self.templates['sample_patients']]
    
    def _generate_conditions_by_age(self, age: int) -> List[str]:
        age_group = self._get_age_group(age)
        conditions = self.templates['conditions_by_age'][age_group]
        return random.sample(conditions, k=random.randint(1, 3))
    
    def _get_age_group(self, age: int) -> str:
        for group, range_data in self.templates['age_groups'].items():
            if range_data['min'] <= age <= range_data['max']:
                return group
        return 'middle'
    
    def _get_medications_for_conditions(self, conditions: List[str]) -> List[str]:
        medications = []
        for condition in conditions:
            if condition in self.templates['medications']:
                meds = self.templates['medications'][condition]
                medications.extend(random.sample(meds, k=1))
        return medications
    
    def _get_random_allergies(self) -> List[str]:
        allergies = self.templates['allergies']
        return random.sample(allergies, k=random.randint(0, 2))
    
    def _save_patients(self, patients: List[PatientData]):
        for patient in patients:
            try:
                self.db_manager.create_patient(patient)
            except Exception:
                pass
    
    def _add_medical_history(self):
        for query_data in self.templates['sample_queries']:
            self._create_medical_record(query_data)
    
    def _create_medical_record(self, query_data: Dict):
        try:
            query = MedicalQuery(
                query_id=str(uuid.uuid4()),
                patient_id=query_data["patient_id"],
                query_text=query_data["query"],
                specialty=query_data["specialty"]
            )
            query_id = self.db_manager.store_medical_query(query)
            
            response = QueryResponse(
                response_id=str(uuid.uuid4()),
                query_id=query_id,
                response_text=query_data["response"],
                confidence_score=0.85,
                sources_used=["pubmed", "clinical_guidelines"],
                model_used="medical_lora"
            )
            response_id = self.db_manager.store_query_response(response)
            
            self._create_history_record(query_data["patient_id"], query_id, response_id)
        except Exception:
            pass
    
    def _create_history_record(self, patient_id: str, query_id: str, response_id: str):
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO medical_history (history_id, patient_id, query_id, response_id, interaction_type)
                    VALUES (?, ?, ?, ?, ?)
                ''', (str(uuid.uuid4()), patient_id, query_id, response_id, "consultation"))
                conn.commit()
        except Exception:
            pass

def main():
    populator = PatientDataPopulator()
    count = populator.populate_database()
    print(f"Database populated with {count} patients")

if __name__ == "__main__":
    main() 