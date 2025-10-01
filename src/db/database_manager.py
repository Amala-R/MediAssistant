import sqlite3
import json
import uuid
from pathlib import Path
from typing import List, Dict, Optional, Any
from datetime import datetime, timedelta
from contextlib import contextmanager

from src.config.config import Config
from src.db.models import PatientData, MedicalQuery, MedicalDocument, QueryResponse, MedicalHistory, CaveatRecord

class DatabaseManager:
    def __init__(self):
        self.config = Config()
        self.db_path = self.config.get('database')['path']
        self.connection_timeout = self.config.get('database')['connection_timeout']
        self._ensure_data_directory()
        self._initialize_database()

    def _ensure_data_directory(self):
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def get_connection(self):
        conn = sqlite3.connect(self.db_path, timeout=self.connection_timeout)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def _initialize_database(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Patients table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS patients (
                    patient_id TEXT PRIMARY KEY,
                    age INTEGER,
                    gender TEXT CHECK(gender IN ('male', 'female', 'other')),
                    medical_conditions TEXT,
                    medications TEXT,
                    allergies TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # Medical queries table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS medical_queries (
                    query_id TEXT PRIMARY KEY,
                    patient_id TEXT,
                    query_text TEXT NOT NULL,
                    query_type TEXT DEFAULT 'general',
                    specialty TEXT,
                    urgency_level TEXT DEFAULT 'normal' CHECK(urgency_level IN ('low', 'normal', 'high', 'urgent')),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (patient_id) REFERENCES patients (patient_id)
                )
            ''')

            # Medical documents table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS medical_documents (
                    doc_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    abstract TEXT,
                    authors TEXT,
                    publication_date TIMESTAMP,
                    source TEXT NOT NULL,
                    source_id TEXT,
                    doi TEXT,
                    keywords TEXT,
                    medical_specialty TEXT,
                    evidence_level TEXT,
                    embedding BLOB,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # Query responses table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS query_responses (
                    response_id TEXT PRIMARY KEY,
                    query_id TEXT NOT NULL,
                    response_text TEXT NOT NULL,
                    confidence_score REAL CHECK(confidence_score >= 0.0 AND confidence_score <= 1.0),
                    sources_used TEXT,
                    caveats TEXT,
                    processing_time REAL,
                    model_used TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (query_id) REFERENCES medical_queries (query_id)
                )
            ''')

            # Medical history table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS medical_history (
                    history_id TEXT PRIMARY KEY,
                    patient_id TEXT NOT NULL,
                    query_id TEXT NOT NULL,
                    response_id TEXT NOT NULL,
                    interaction_type TEXT DEFAULT 'consultation',
                    outcome TEXT,
                    follow_up_required BOOLEAN DEFAULT FALSE,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (patient_id) REFERENCES patients (patient_id),
                    FOREIGN KEY (query_id) REFERENCES medical_queries (query_id),
                    FOREIGN KEY (response_id) REFERENCES query_responses (response_id)
                )
            ''')

            # Caveats table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS caveats (
                    caveat_id TEXT PRIMARY KEY,
                    response_id TEXT NOT NULL,
                    caveat_type TEXT NOT NULL,
                    severity TEXT DEFAULT 'medium' CHECK(severity IN ('low', 'medium', 'high')),
                    description TEXT NOT NULL,
                    recommendation TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (response_id) REFERENCES query_responses (response_id)
                )
            ''')

            # Patient medications table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS patient_medications (
                    medication_id TEXT PRIMARY KEY,
                    patient_id TEXT,
                    name TEXT NOT NULL,
                    dosage TEXT,
                    frequency TEXT,
                    start_date DATE,
                    end_date DATE,
                    effectiveness TEXT,
                    side_effects TEXT,
                    active BOOLEAN DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (patient_id) REFERENCES patients (patient_id)
                )
            ''')
            
            # Patient conditions table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS patient_conditions (
                    condition_id TEXT PRIMARY KEY,
                    patient_id TEXT,
                    name TEXT NOT NULL,
                    type TEXT,
                    severity TEXT,
                    diagnosis_date DATE,
                    controlled BOOLEAN DEFAULT 0,
                    contraindications TEXT,
                    allergen TEXT,
                    active BOOLEAN DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (patient_id) REFERENCES patients (patient_id)
                )
            ''')

            # Create indexes for better performance
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_queries_patient ON medical_queries(patient_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_documents_source ON medical_documents(source)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_responses_query ON query_responses(query_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_history_patient ON medical_history(patient_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_caveats_response ON caveats(response_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_medications_patient ON patient_medications(patient_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_conditions_patient ON patient_conditions(patient_id)')

            conn.commit()

    def create_patient(self, patient_data: PatientData) -> str:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO patients (patient_id, age, gender, medical_conditions, medications, allergies)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                patient_data.patient_id,
                patient_data.age,
                patient_data.gender,
                json.dumps(patient_data.medical_conditions),
                json.dumps(patient_data.medications),
                json.dumps(patient_data.allergies)
            ))
            conn.commit()
            return patient_data.patient_id

    def get_patient(self, patient_id: str) -> Optional[PatientData]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM patients WHERE patient_id = ?', (patient_id,))
            row = cursor.fetchone()
            if row:
                return PatientData(
                    patient_id=row['patient_id'],
                    age=row['age'],
                    gender=row['gender'],
                    medical_conditions=json.loads(row['medical_conditions'] or '[]'),
                    medications=json.loads(row['medications'] or '[]'),
                    allergies=json.loads(row['allergies'] or '[]'),
                    created_at=datetime.fromisoformat(row['created_at']),
                    updated_at=datetime.fromisoformat(row['updated_at'])
                )
        return None

    def store_medical_query(self, query: MedicalQuery) -> str:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO medical_queries (query_id, patient_id, query_text, query_type, specialty, urgency_level)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                query.query_id,
                query.patient_id,
                query.query_text,
                query.query_type,
                query.specialty,
                query.urgency_level
            ))
            conn.commit()
            return query.query_id

    def store_medical_document(self, document: MedicalDocument, embedding: Optional[bytes] = None) -> str:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO medical_documents 
                (doc_id, title, content, abstract, authors, publication_date, source, source_id, doi, keywords, medical_specialty, evidence_level, embedding)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                document.doc_id,
                document.title,
                document.content,
                document.abstract,
                json.dumps(document.authors),
                document.publication_date,
                document.source,
                document.source_id,
                document.doi,
                json.dumps(document.keywords),
                document.medical_specialty,
                document.evidence_level,
                embedding
            ))
            conn.commit()
            return document.doc_id

    def store_query_response(self, response: QueryResponse) -> str:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO query_responses 
                (response_id, query_id, response_text, confidence_score, sources_used, caveats, processing_time, model_used)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                response.response_id,
                response.query_id,
                response.response_text,
                response.confidence_score,
                json.dumps(response.sources_used),
                json.dumps(response.caveats),
                response.processing_time,
                response.model_used
            ))
            conn.commit()
            return response.response_id
    
    def store_medical_history(self, history: 'MedicalHistory') -> str:
        """Store a medical history record linking patient, query, and response"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO medical_history 
                (history_id, patient_id, query_id, response_id, interaction_type, outcome, follow_up_required, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                history.history_id,
                history.patient_id,
                history.query_id,
                history.response_id,
                history.interaction_type,
                history.outcome,
                history.follow_up_required,
                history.notes
            ))
            conn.commit()
            return history.history_id

    def get_patient_history(self, patient_id: str, limit: int = 10) -> List[Dict]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT h.*, q.query_text, r.response_text, r.confidence_score
                FROM medical_history h
                JOIN medical_queries q ON h.query_id = q.query_id
                JOIN query_responses r ON h.response_id = r.response_id
                WHERE h.patient_id = ?
                ORDER BY h.created_at DESC
                LIMIT ?
            ''', (patient_id, limit))
            return [dict(row) for row in cursor.fetchall()]

    def get_patient_medications(self, patient_id: str) -> List[Dict]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM patient_medications 
                WHERE patient_id = ? AND active = 1
                ORDER BY start_date DESC
            ''', (patient_id,))
            return [dict(row) for row in cursor.fetchall()]
    
    def get_patient_conditions(self, patient_id: str) -> List[Dict]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM patient_conditions 
                WHERE patient_id = ? AND active = 1
                ORDER BY diagnosis_date DESC
            ''', (patient_id,))
            return [dict(row) for row in cursor.fetchall()]

    def get_documents_by_ids(self, doc_ids: List[str]) -> List[Dict]:
        if not doc_ids:
            return []
        
        placeholders = ','.join(['?' for _ in doc_ids])
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(f'''
                SELECT doc_id, title, content, abstract, source, publication_date
                FROM medical_documents 
                WHERE doc_id IN ({placeholders})
            ''', doc_ids)
            return [dict(row) for row in cursor.fetchall()]

    def cleanup_old_data(self, days_old: int = 30):
        cutoff_date = datetime.now() - timedelta(days=days_old)
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM medical_documents WHERE created_at < ?', (cutoff_date,))
            conn.commit()

    def delete_patient_record(self, patient_id: str) -> bool:
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                self._delete_patient_dependencies(cursor, patient_id)
                cursor.execute('DELETE FROM patients WHERE patient_id = ?', (patient_id,))
                success = cursor.rowcount > 0
                conn.commit()
                return success
        except Exception:
            return False
    
    def _delete_patient_dependencies(self, cursor, patient_id: str):
        dependencies = [
            'DELETE FROM medical_history WHERE patient_id = ?',
            '''DELETE FROM query_responses 
               WHERE query_id IN (SELECT query_id FROM medical_queries WHERE patient_id = ?)''',
            'DELETE FROM medical_queries WHERE patient_id = ?'
        ]
        
        for query in dependencies:
            cursor.execute(query, (patient_id,))
        
        self._delete_optional_table(cursor, 'patient_conditions', patient_id)
    
    def _delete_optional_table(self, cursor, table_name: str, patient_id: str):
        try:
            cursor.execute(f'DELETE FROM {table_name} WHERE patient_id = ?', (patient_id,))
        except sqlite3.OperationalError:
            pass
    
    def patient_exists(self, patient_id: str) -> bool:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT 1 FROM patients WHERE patient_id = ? LIMIT 1', (patient_id,))
            return cursor.fetchone() is not None

    def generate_id(self) -> str:
        return str(uuid.uuid4()) 