#!/usr/bin/env python3

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent / "src"))

from src.ingestion.pubmed_client import PubMedClient
from src.db.database_manager import DatabaseManager
from src.db.models import MedicalDocument
from src.retrieval.vector_store import VectorStore
from src.utils.embedding_generator import EmbeddingGenerator
from populate_patient_data import PatientDataPopulator
import uuid
from datetime import datetime

class MedicalSystemSetup:
    def __init__(self):
        self.db_manager = DatabaseManager()
        self.pubmed_client = PubMedClient()
        self.embedding_generator = EmbeddingGenerator()
        self.vector_store = VectorStore()
        
    def setup_complete_system(self):
        print("Setting up complete medical system...")
        
        self._clear_all_tables()
        self._setup_medical_documents()
        self._setup_vector_store()
        self._setup_patient_data()
        
        print("Medical system setup complete!")
    
    def _clear_all_tables(self):
        print("Clearing existing data...")
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                tables = [
                    'caveats', 'medical_history', 'query_responses', 
                    'medical_queries', 'patient_conditions', 'patient_medications',
                    'patients', 'medical_documents'
                ]
                for table in tables:
                    cursor.execute(f'DELETE FROM {table}')
                conn.commit()
        except Exception:
            pass
    
    def _setup_medical_documents(self):
        print("Fetching medical documents from PubMed...")
        
        medical_queries = [
            "myocardial infarction diagnosis treatment",
            "diabetes mellitus management guidelines", 
            "pneumonia clinical diagnosis",
            "hypertension treatment protocols",
            "asthma management guidelines"
        ]
        
        for query in medical_queries:
            try:
                articles = self.pubmed_client.search_and_fetch(query, max_results=3)
                for article in articles:
                    if article.get('abstract'):
                        doc = self._create_medical_document(article)
                        self.db_manager.store_medical_document(doc)
            except Exception:
                continue
    
    def _create_medical_document(self, article):
        return MedicalDocument(
            doc_id=article.get('pmid', str(uuid.uuid4())),
            title=article['title'],
            content=article['abstract'],
            abstract=article['abstract'][:500],
            authors=article.get('authors', []),
            publication_date=article.get('publication_date'),
            source='pubmed',
            source_id=article.get('pmid'),
            doi=article.get('doi'),
            keywords=article.get('keywords', []),
            medical_specialty=self._determine_specialty(article['title']),
            evidence_level='high'
        )
    
    def _determine_specialty(self, title):
        title_lower = title.lower()
        specialties = {
            'cardiology': ['heart', 'cardiac', 'myocardial', 'coronary'],
            'pulmonology': ['lung', 'pneumonia', 'respiratory', 'asthma'],
            'endocrinology': ['diabetes', 'insulin', 'glucose'],
            'general_medicine': []
        }
        
        for specialty, keywords in specialties.items():
            if any(keyword in title_lower for keyword in keywords):
                return specialty
        return 'general_medicine'
    
    def _setup_vector_store(self):
        print("Building vector store...")
        try:
            documents = self._get_all_documents()
            if documents:
                self.vector_store.build_index(documents)
        except Exception:
            pass
    
    def _get_all_documents(self):
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT doc_id, title, content FROM medical_documents')
                return [{'id': row[0], 'title': row[1], 'content': row[2]} 
                       for row in cursor.fetchall()]
        except Exception:
            return []
    
    def _setup_patient_data(self):
        print("Setting up patient data...")
        populator = PatientDataPopulator()
        populator.populate_database()

def main():
    setup = MedicalSystemSetup()
    setup.setup_complete_system()

if __name__ == "__main__":
    main() 