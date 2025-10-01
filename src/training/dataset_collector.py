import os
import json
from typing import Dict, List, Any

from src.config.config import Config
from src.ingestion.pubmed_client import PubMedClient

class MedicalDatasetCollector:
    def __init__(self):
        self.config = Config()
        self.pubmed_client = PubMedClient()
        self.output_dir = 'data/training'
        os.makedirs(self.output_dir, exist_ok=True)
        
    def collect_all_datasets(self):
        datasets = {}
        
        print("Collecting from PubMed API...")
        datasets['pubmed_research'] = self.collect_pubmed_research()
        
        print("Loading base samples...")
        datasets['base_samples'] = self.load_base_samples()
        
        combined_dataset = []
        for dataset_name, data in datasets.items():
            if data:
                combined_dataset.extend(data)
                print(f"Added {len(data)} examples from {dataset_name}")
        
        self.save_dataset(combined_dataset, 'medical_combined.json')
        self.create_specialty_datasets(combined_dataset)
        
        print(f"Collected {len(combined_dataset)} training examples")
        return combined_dataset
        
    def collect_pubmed_research(self):
        medical_queries = [
            "myocardial infarction treatment 2024",
            "diabetes mellitus management guidelines",
            "pneumonia diagnosis clinical",
            "hypertension treatment protocols",
            "stroke emergency management"
        ]
        
        training_data = []
        for query in medical_queries:
            try:
                articles = self.pubmed_client.search_and_fetch(query, max_results=5)
                for article in articles:
                    if article.get('abstract'):
                        training_example = {
                            "instruction": "Based on this medical research, provide clinical insights.",
                            "input": f"Research Title: {article['title']}\n\nQuestion: What are the key clinical findings?",
                            "output": article['abstract'][:500] + "..." if len(article['abstract']) > 500 else article['abstract'],
                            "specialty": self.determine_specialty_from_keywords(article.get('keywords', [])),
                            "source": "pubmed_api",
                            "confidence": 0.9,
                            "pmid": article.get('pmid'),
                            "doi": article.get('doi')
                        }
                        training_data.append(training_example)
            except Exception as e:
                print(f"Error fetching from PubMed for query '{query}': {e}")
        
        return training_data
    
    def determine_specialty_from_keywords(self, keywords):
        keyword_specialty_map = {
            'cardiology': ['heart', 'cardiac', 'myocardial', 'coronary', 'hypertension'],
            'pulmonology': ['lung', 'pneumonia', 'respiratory', 'asthma'],
            'endocrinology': ['diabetes', 'insulin', 'glucose', 'hormone'],
            'neurology': ['stroke', 'brain', 'neurological', 'seizure'],
            'emergency_medicine': ['emergency', 'acute', 'trauma', 'critical']
        }
        
        keywords_lower = [k.lower() for k in keywords]
        for specialty, terms in keyword_specialty_map.items():
            if any(term in ' '.join(keywords_lower) for term in terms):
                return specialty
        return 'general_medicine'
    
    def load_base_samples(self):
        base_samples_path = os.path.join(self.output_dir, 'base_samples.json')
        
        if os.path.exists(base_samples_path):
            with open(base_samples_path, 'r') as f:
                base_data = json.load(f)
            
            combined_base = []
            for dataset_name, data in base_data.items():
                combined_base.extend(data)
            return combined_base
        else:
            return self.create_fallback_data()
    
    def create_fallback_data(self):
        return [
            {
            "instruction": "Answer the following medical question.",
            "input": "What is the most common cause of acute myocardial infarction?",
            "output": "The most common cause of acute myocardial infarction is coronary artery thrombosis, typically occurring due to rupture of an atherosclerotic plaque.",
            "specialty": "cardiology",
                "source": "fallback",
            "confidence": 0.9
            }
        ]
        
    def save_dataset(self, dataset: List[Dict[str, Any]], filename: str):
        filepath = os.path.join(self.output_dir, filename)
        with open(filepath, 'w') as f:
            json.dump(dataset, f, indent=2)
            
    def create_specialty_datasets(self, combined_dataset: List[Dict[str, Any]]):
        specialty_data = {}
        
        for item in combined_dataset:
            specialty = item.get("specialty", "general")
            if specialty not in specialty_data:
                specialty_data[specialty] = []
            specialty_data[specialty].append(item)
            
        for specialty, data in specialty_data.items():
            if len(data) >= 1:
                self.save_dataset(data, f"{specialty}_dataset.json")