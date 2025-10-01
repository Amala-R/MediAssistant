#!/usr/bin/env python3

import os
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List

sys.path.append(str(Path(__file__).parent / "src"))

from src.workflow.medical_workflow import MedicalWorkflow
from src.db.database_manager import DatabaseManager
from src.config.config import Config

class HealthcareProfessionalInterface:
    def __init__(self):
        self.config = Config()
        self.db_manager = DatabaseManager()
        self.workflow = MedicalWorkflow()
        
    def start_clinical_session(self):
        self.display_header()
        
        while True:
            self.display_menu()
            choice = input("\nSelect option (1-8): ").strip()
            
            if choice == '8':
                print("Thank you for using Medical AI Assistant.")
                break
                
            self.handle_menu_choice(choice)
    
    def display_header(self):
        print("=" * 80)
        print("MEDICAL AI ASSISTANT - HEALTHCARE PROFESSIONAL INTERFACE")
        print("=" * 80)
        print("Evidence-based diagnosis assistance and treatment recommendations")
        print("DISCLAIMER: For educational purposes only. Always consult healthcare professionals.")
        print("=" * 80)
    
    def display_menu(self):
        self._print_section_header("CLINICAL CONSULTATION OPTIONS")
        options = self._get_menu_options()
        self._print_menu_options(options)
    
    def _get_menu_options(self):
        return [
            "New Patient Consultation",
            "Existing Patient Follow-up", 
            "Symptom Analysis",
            "Treatment Planning",
            "Medication Review",
            "View Patient History",
            "Delete Patient Record",
            "Exit"
        ]
    
    def _print_menu_options(self, options):
        for i, option in enumerate(options, 1):
            print(f"{i}. {option}")
    
    def handle_menu_choice(self, choice):
        handlers = {
            '1': self.new_patient_consultation,
            '2': self.existing_patient_followup,
            '3': self.symptom_analysis,
            '4': self.treatment_planning,
            '5': self.medication_review,
            '6': self.view_patient_history,
            '7': self.delete_patient_record
        }
        
        handler = handlers.get(choice)
        if handler:
            handler()
        else:
            print("Invalid option. Please select 1-8.")
    
    def new_patient_consultation(self):
        self._print_section_header("NEW PATIENT CONSULTATION")
        
        patient_data = self.collect_patient_demographics()
        symptoms = self.collect_presenting_symptoms()
        medical_history = self.collect_medical_history()
        
        self.create_patient_record(patient_data, medical_history)
        
        query = self.build_clinical_query(patient_data, symptoms, medical_history)
        
        print("\nProcessing clinical data...")
        results = self.workflow.run(query, patient_data.get('patient_id'))
        self.display_clinical_results(results, patient_data)
    
    def create_patient_record(self, patient_data: Dict[str, Any], medical_history: Dict[str, Any]):
        from src.db.models import PatientData
        
        try:
            patient = PatientData(
                patient_id=patient_data['patient_id'],
                age=int(patient_data['age']) if patient_data['age'].isdigit() else 0,
                gender=patient_data['gender'],
                medical_conditions=[medical_history.get('past_history', '')],
                medications=[medical_history.get('medications', '')],
                allergies=[medical_history.get('allergies', '')]
            )
            self.db_manager.create_patient(patient)
        except Exception as e:
            print(f"Warning: Could not create patient record: {str(e)}")
    
    def collect_patient_demographics(self) -> Dict[str, Any]:
        print("\nPATIENT DEMOGRAPHICS:")
        patient_id = self._generate_patient_id()
        print(f"Generated Patient ID: {patient_id}")
            
        age = input("Age: ").strip()
        gender = input("Gender (M/F/Other): ").strip()
        
        return {
            'patient_id': patient_id,
            'age': age,
            'gender': gender
        }
    
    def _generate_patient_id(self) -> str:
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM patients")
                count = cursor.fetchone()[0]
                return f"P{count + 1:03d}"
        except Exception:
            return f"P{datetime.now().strftime('%H%M%S')}"
    
    def collect_presenting_symptoms(self) -> Dict[str, Any]:
        print("\nPRESENTING SYMPTOMS:")
        chief_complaint = input("Chief complaint: ").strip()
        
        print("\nSymptom details (press Enter to skip any):")
        symptom_fields = [
            ('onset', 'Onset (when did symptoms start?)'),
            ('duration', 'Duration'),
            ('severity', 'Severity (1-10 scale)'),
            ('location', 'Location/radiation'),
            ('quality', 'Quality/character'),
            ('aggravating_factors', 'Aggravating factors'),
            ('relieving_factors', 'Relieving factors'),
            ('associated_symptoms', 'Associated symptoms')
        ]
        
        symptoms = {'chief_complaint': chief_complaint}
        for field, prompt in symptom_fields:
            symptoms[field] = input(f"{prompt}: ").strip()
        
        return symptoms
    
    def collect_medical_history(self) -> Dict[str, Any]:
        print("\nMEDICAL HISTORY:")
        history_fields = [
            ('past_medical_history', 'Past medical history (conditions)'),
            ('medications', 'Current medications'),
            ('allergies', 'Allergies'),
            ('family_history', 'Relevant family history'),
            ('social_history', 'Social history (smoking, alcohol, etc.)')
        ]
        
        history = {}
        for field, prompt in history_fields:
            history[field] = input(f"{prompt}: ").strip()
        
        return history
    
    def build_clinical_query(self, patient_data: Dict, symptoms: Dict, history: Dict) -> str:
        query_parts = []
        
        age = patient_data.get('age', 'unknown age')
        gender = patient_data.get('gender', 'unknown gender')
        query_parts.append(f"{age}-year-old {gender} patient")
        
        if symptoms.get('chief_complaint'):
            query_parts.append(f"presents with {symptoms['chief_complaint']}")
        
        symptom_details = self.build_symptom_details(symptoms)
        if symptom_details:
            query_parts.append(f"Symptom characteristics: {symptom_details}")
        
        history_details = self.build_history_details(history)
        query_parts.extend(history_details)
        
        return ". ".join(query_parts) + ". Please provide differential diagnoses and treatment recommendations."
    
    def build_symptom_details(self, symptoms: Dict) -> str:
        detail_fields = ['onset', 'duration', 'severity', 'location', 'associated_symptoms']
        details = []
        
        for field in detail_fields:
            value = symptoms.get(field)
            if value:
                if field == 'severity':
                    details.append(f"severity: {value}/10")
                else:
                    details.append(f"{field}: {value}")
        
        return ', '.join(details)
    
    def build_history_details(self, history: Dict) -> List[str]:
        details = []
        history_fields = [
            ('past_medical_history', 'Past medical history'),
            ('medications', 'Current medications'),
            ('allergies', 'Allergies')
        ]
        
        for field, label in history_fields:
            value = history.get(field)
            if value:
                details.append(f"{label}: {value}")
        
        return details
    
    def existing_patient_followup(self):
        self._print_section_header("EXISTING PATIENT FOLLOW-UP")
        
        patient_id = input("Enter Patient ID: ").strip()
        if not patient_id:
            print("Patient ID is required for follow-up.")
            return
        
        follow_up_reason = input("Reason for follow-up: ").strip()
        current_symptoms = input("Current symptoms/concerns: ").strip()
        treatment_response = input("Response to previous treatment: ").strip()
        
        query = f"Follow-up for patient {patient_id}. Reason: {follow_up_reason}. Current symptoms: {current_symptoms}. Treatment response: {treatment_response}. Please assess progress and adjust treatment plan as needed."
        
        print("\nProcessing follow-up consultation...")
        results = self.workflow.run(query, patient_id)
        self.display_clinical_results(results, {'patient_id': patient_id})
    
    def symptom_analysis(self):
        self._print_section_header("SYMPTOM ANALYSIS")
        
        symptoms = input("Describe symptoms: ").strip()
        patient_context = input("Patient context (age, gender, relevant history): ").strip()
        
        query = f"Symptom analysis for {patient_context}. Symptoms: {symptoms}. Please provide differential diagnoses based on symptom presentation."
        
        print("\nAnalyzing symptoms...")
        results = self.workflow.run(query)
        self.display_clinical_results(results)
    
    def treatment_planning(self):
        self._print_section_header("TREATMENT PLANNING")
        
        diagnosis = input("Primary diagnosis: ").strip()
        patient_factors = input("Patient factors (age, comorbidities, etc.): ").strip()
        treatment_goals = input("Treatment goals: ").strip()
        
        query = f"Treatment planning for {diagnosis}. Patient factors: {patient_factors}. Treatment goals: {treatment_goals}. Please recommend evidence-based treatment options."
        
        print("\nDeveloping treatment plan...")
        results = self.workflow.run(query)
        self.display_clinical_results(results)
    
    def medication_review(self):
        self._print_section_header("MEDICATION REVIEW")
        
        patient_id = input("Patient ID (optional, press Enter to skip): ").strip()
        if not patient_id:
            patient_id = None
        
        current_medications = input("Current medications: ").strip()
        patient_conditions = input("Patient conditions: ").strip()
        concerns = input("Specific concerns or symptoms: ").strip()
        
        query = f"Medication review. Current medications: {current_medications}. Patient conditions: {patient_conditions}. Concerns: {concerns}. Please assess for interactions, side effects, and optimization opportunities."
        
        print("\nReviewing medications...")
        results = self.workflow.run(query, patient_id)
        
        if patient_id:
            self.display_clinical_results(results, {'patient_id': patient_id})
        else:
            self.display_clinical_results(results)
    
    def view_patient_history(self):
        self._print_section_header("PATIENT HISTORY")
        
        patient_id = input("Enter Patient ID: ").strip()
        if not patient_id:
            print("Patient ID is required.")
            return
        
        try:
            history = self.db_manager.get_patient_history(patient_id, limit=10)
            if history:
                self.display_patient_history(patient_id, history)
            else:
                print(f"No history found for patient {patient_id}")
        except Exception as e:
            print(f"Error retrieving patient history: {str(e)}")
    
    def display_patient_history(self, patient_id: str, history: List[Dict]):
        print(f"\nPatient History for {patient_id}:")
        print("-" * 40)
        
        for i, record in enumerate(history, 1):
            date = record.get('created_at', 'Unknown')
            query = record.get('query_text', 'N/A')[:100]
            response = record.get('response_text', 'N/A')[:100]
            
            print(f"{i}. Date: {date}")
            print(f"   Query: {query}...")
            print(f"   Response: {response}...")
            print()
    
    def delete_patient_record(self):
        self._display_deletion_header()
        
        patient_id = self._get_patient_id_for_deletion()
        if not patient_id:
            return
            
        if not self._validate_patient_exists(patient_id):
            return
            
        self._show_patient_deletion_preview(patient_id)
        
        if not self._confirm_patient_deletion(patient_id):
            return
            
        self._execute_patient_deletion(patient_id)
    
    def _display_deletion_header(self):
        self._print_section_header("DELETE PATIENT RECORD")
        print("WARNING: This action will permanently delete all patient data!")
        print("This includes: medical history, consultations, queries, and responses.")
    
    def _get_patient_id_for_deletion(self):
        patient_id = input("\nEnter Patient ID to delete: ").strip()
        if not patient_id:
            print("Patient ID is required.")
        return patient_id
    
    def _validate_patient_exists(self, patient_id):
        if not self.db_manager.patient_exists(patient_id):
            print(f"Patient {patient_id} not found in the database.")
            return False
        return True
    
    def _show_patient_deletion_preview(self, patient_id):
        try:
            history = self.db_manager.get_patient_history(patient_id, limit=3)
            if history:
                print(f"\nPatient {patient_id} has {len(history)} consultation record(s).")
                print("Recent consultations:")
                self._display_consultation_preview(history[:3])
        except Exception:
            print("Could not retrieve patient history.")
    
    def _display_consultation_preview(self, history):
        for record in history:
            date = record.get('created_at', 'Unknown')
            query = record.get('query_text', 'N/A')[:50]
            print(f"  - {date}: {query}...")
    
    def _confirm_patient_deletion(self, patient_id):
        print(f"\nFINAL WARNING: You are about to permanently delete patient {patient_id}")
        
        if not self._get_deletion_confirmation():
            return False
            
        if not self._get_patient_id_confirmation(patient_id):
            return False
            
        return True
    
    def _get_deletion_confirmation(self):
        confirmation = input("Type 'DELETE' to confirm (case-sensitive): ").strip()
        if confirmation != 'DELETE':
            print("Deletion cancelled.")
            return False
        return True
    
    def _get_patient_id_confirmation(self, patient_id):
        confirmation = input(f"Type the patient ID '{patient_id}' to confirm: ").strip()
        if confirmation != patient_id:
            print("Patient ID mismatch. Deletion cancelled.")
            return False
        return True
    
    def _execute_patient_deletion(self, patient_id):
        print(f"\nDeleting patient record for {patient_id}...")
        success = self.db_manager.delete_patient_record(patient_id)
        
        if success:
            print("Patient record successfully deleted.")
            print("All associated medical history, consultations, and data have been removed.")
        else:
            print("Failed to delete patient record.")
            print("The patient may not exist or there was a database error.")
    
    def _print_section_header(self, title):
        print("\n" + "=" * 50)
        print(title)
        print("=" * 50)
    
    def display_clinical_results(self, results: Dict[str, Any], patient_data: Dict = None):
        print("\n" + "=" * 80)
        print("CLINICAL AI ANALYSIS RESULTS")
        print("=" * 80)
        
        if not results.get('success'):
            print("ANALYSIS FAILED")
            if results.get('error'):
                print(f"Error: {results['error']}")
            return
        
        if patient_data:
            print(f"Patient ID: {patient_data.get('patient_id', 'N/A')}")
            print("-" * 40)
        
        response = results.get('response', 'No response generated')
        print("AI CLINICAL ANALYSIS:")
        print("-" * 40)
        print(response)
        
        self.display_analysis_metadata(results)
        self.display_evidence_sources(results)
        self.display_clinical_caveats(results)
        self.display_disclaimer()
    
    def display_analysis_metadata(self, results: Dict[str, Any]):
        print(f"\nANALYSIS METADATA:")
        print("-" * 40)
        
        confidence = results.get('confidence_score', 0.0)
        print(f"Confidence Score: {confidence:.1%}")
        
        query_type = results.get('query_type')
        if query_type:
            print(f"Query Type: {query_type.title()}")
        
        specialty = results.get('medical_specialty')
        if specialty:
            print(f"Medical Specialty: {specialty.title()}")
        
        processing_time = results.get('processing_time')
        if processing_time:
            print(f"Processing Time: {processing_time:.2f} seconds")
    
    def display_evidence_sources(self, results: Dict[str, Any]):
        sources = results.get('sources', [])
        if not sources:
            return
        
        print(f"\nEVIDENCE SOURCES ({len(sources)} documents):")
        print("-" * 40)
        
        for i, source in enumerate(sources[:5], 1):
            title = source.get('title', 'Unknown')[:60]
            source_name = source.get('source', 'Unknown')
            relevance = source.get('relevance_score', 0.0)
            
            print(f"{i}. {title}...")
            print(f"   Source: {source_name} | Relevance: {relevance:.1%}")
    
    def display_clinical_caveats(self, results: Dict[str, Any]):
        caveats = results.get('caveats', [])
        if caveats:
            print(f"\nCLINICAL CAVEATS ({len(caveats)} warnings):")
            print("-" * 40)
            for i, caveat in enumerate(caveats, 1):
                severity = caveat.get('severity', 'medium').upper()
                description = caveat.get('description', '')
                print(f"{i}. [{severity}] {description}")
        
        if results.get('requires_human_review'):
            print(f"\nHUMAN REVIEW REQUIRED")
            print("-" * 40)
            print("This analysis requires review by a qualified healthcare professional")
            print("before making any clinical decisions.")
    
    def display_disclaimer(self):
        print("\n" + "=" * 80)
        print("MEDICAL DISCLAIMER: This AI analysis is for educational and research purposes only.")
        print("Always consult qualified healthcare professionals for medical decisions.")
        print("=" * 80)

def main():
    try:
        interface = HealthcareProfessionalInterface()
        interface.start_clinical_session()
    except KeyboardInterrupt:
        print("\n\nSession interrupted by user. Goodbye!")
    except Exception as e:
        print(f"\nSystem error: {str(e)}")
        print("Please check your configuration and try again.")

if __name__ == "__main__":
    main() 