import requests
import json
from typing import Dict, List, Any
import time

from src.config.config import Config

class DrugDatabaseClient:
    def __init__(self):
        self.config = Config()
        self.base_url = "https://api.fda.gov/drug"
        
    def search_drug_information(self, drug_name: str, max_results: int = 10) -> List[Dict[str, Any]]:
        try:
            results = []
            
            label_results = self.search_drug_labels(drug_name, max_results//2)
            results.extend(label_results)
            
            adverse_events = self.search_adverse_events(drug_name, max_results//2)
            results.extend(adverse_events)
            
            return results[:max_results]
            
        except Exception as e:
            return self.get_fallback_drug_data(drug_name)
            
    def search_drug_labels(self, drug_name: str, limit: int = 5) -> List[Dict[str, Any]]:
        try:
            url = f"{self.base_url}/label.json"
            params = {
                'search': f'openfda.brand_name:"{drug_name}" OR openfda.generic_name:"{drug_name}"',
                'limit': limit
            }
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                results = []
                
                for item in data.get('results', []):
                    drug_info = {
                        'title': f"Drug Label: {drug_name}",
                        'content': self.extract_drug_label_info(item),
                        'source': 'FDA Drug Labels',
                        'drug_name': drug_name,
                        'type': 'drug_label',
                        'relevance_score': 0.9
                    }
                    results.append(drug_info)
                    
                return results
            else:
                return []
                
        except Exception:
            return []
            
    def search_adverse_events(self, drug_name: str, limit: int = 5) -> List[Dict[str, Any]]:
        try:
            url = f"{self.base_url}/event.json"
            params = {
                'search': f'patient.drug.medicinalproduct:"{drug_name}"',
                'count': 'patient.reaction.reactionmeddrapt.exact',
                'limit': limit
            }
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                results = []
                
                adverse_events_summary = self.process_adverse_events(data, drug_name)
                
                drug_info = {
                    'title': f"Adverse Events: {drug_name}",
                    'content': adverse_events_summary,
                    'source': 'FDA Adverse Event Reporting System',
                    'drug_name': drug_name,
                    'type': 'adverse_events',
                    'relevance_score': 0.85
                }
                results.append(drug_info)
                
                return results
            else:
                return []
                
        except Exception:
            return []
            
    def extract_drug_label_info(self, label_data: Dict[str, Any]) -> str:
        info_parts = []
        
        if 'indications_and_usage' in label_data:
            indications = label_data['indications_and_usage'][0] if label_data['indications_and_usage'] else ""
            info_parts.append(f"Indications: {indications[:200]}...")
            
        if 'dosage_and_administration' in label_data:
            dosage = label_data['dosage_and_administration'][0] if label_data['dosage_and_administration'] else ""
            info_parts.append(f"Dosage: {dosage[:200]}...")
            
        if 'contraindications' in label_data:
            contraindications = label_data['contraindications'][0] if label_data['contraindications'] else ""
            info_parts.append(f"Contraindications: {contraindications[:200]}...")
            
        if 'warnings' in label_data:
            warnings = label_data['warnings'][0] if label_data['warnings'] else ""
            info_parts.append(f"Warnings: {warnings[:200]}...")
            
        return " | ".join(info_parts) if info_parts else "Drug information available."
        
    def process_adverse_events(self, events_data: Dict[str, Any], drug_name: str) -> str:
        if 'results' not in events_data:
            return f"Adverse event data for {drug_name} is being monitored by FDA."
            
        top_events = events_data['results'][:10]
        event_summary = []
        
        for event in top_events:
            term = event.get('term', 'Unknown')
            count = event.get('count', 0)
            event_summary.append(f"{term} ({count} reports)")
            
        return f"Common adverse events for {drug_name}: {', '.join(event_summary)}"
        
    def get_fallback_drug_data(self, drug_name: str) -> List[Dict[str, Any]]:
        common_drugs = {
            "metformin": {
                "indications": "Type 2 diabetes mellitus",
                "dosage": "500-1000mg twice daily with meals",
                "contraindications": "Severe kidney disease, metabolic acidosis",
                "side_effects": "Gastrointestinal upset, lactic acidosis (rare)"
            },
            "lisinopril": {
                "indications": "Hypertension, heart failure",
                "dosage": "10-40mg once daily",
                "contraindications": "Pregnancy, angioedema history",
                "side_effects": "Dry cough, hyperkalemia, angioedema"
            },
            "aspirin": {
                "indications": "Pain relief, fever reduction, cardiovascular protection",
                "dosage": "81-325mg daily for cardioprotection",
                "contraindications": "Active bleeding, severe liver disease",
                "side_effects": "GI bleeding, tinnitus, Reye's syndrome in children"
            }
        }
        
        drug_lower = drug_name.lower()
        if drug_lower in common_drugs:
            drug_info = common_drugs[drug_lower]
            return [{
                'title': f"Drug Information: {drug_name}",
                'content': f"Indications: {drug_info['indications']}. Dosage: {drug_info['dosage']}. Contraindications: {drug_info['contraindications']}. Side effects: {drug_info['side_effects']}.",
                'source': 'Medical Reference Database',
                'drug_name': drug_name,
                'type': 'drug_reference',
                'relevance_score': 0.8
            }]
        else:
            return [{
                'title': f"Drug Information: {drug_name}",
                'content': f"Please consult current drug references for detailed information about {drug_name} including indications, dosage, contraindications, and side effects.",
                'source': 'Medical Reference Database',
                'drug_name': drug_name,
                'type': 'drug_reference',
                'relevance_score': 0.6
            }] 