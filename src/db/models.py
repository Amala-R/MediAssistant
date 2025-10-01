from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

class PatientData(BaseModel):
    patient_id: str = Field(..., description="Unique patient identifier")
    age: Optional[int] = Field(None, ge=0, le=150)
    gender: Optional[str] = Field(None, pattern="^(male|female|other)$")
    medical_conditions: Optional[List[str]] = Field(default_factory=list)
    medications: Optional[List[str]] = Field(default_factory=list)
    allergies: Optional[List[str]] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

class MedicalQuery(BaseModel):
    query_id: str = Field(..., description="Unique query identifier")
    patient_id: Optional[str] = Field(None)
    query_text: str = Field(..., min_length=1, max_length=1000)
    query_type: str = Field(default="general")
    specialty: Optional[str] = Field(None)
    urgency_level: str = Field(default="normal", pattern="^(low|normal|high|urgent)$")
    created_at: datetime = Field(default_factory=datetime.now)

class MedicalDocument(BaseModel):
    doc_id: str = Field(..., description="Unique document identifier")
    title: str = Field(..., min_length=1)
    content: str = Field(..., min_length=1)
    abstract: Optional[str] = Field(None)
    authors: Optional[List[str]] = Field(default_factory=list)
    publication_date: Optional[datetime] = Field(None)
    source: str = Field(..., description="Source of the document")
    source_id: Optional[str] = Field(None)
    doi: Optional[str] = Field(None)
    keywords: Optional[List[str]] = Field(default_factory=list)
    medical_specialty: Optional[str] = Field(None)
    evidence_level: Optional[str] = Field(None)
    created_at: datetime = Field(default_factory=datetime.now)

class QueryResponse(BaseModel):
    response_id: str = Field(..., description="Unique response identifier")
    query_id: str = Field(..., description="Associated query ID")
    response_text: str = Field(..., min_length=1)
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    sources_used: List[str] = Field(default_factory=list)
    caveats: Optional[List[str]] = Field(default_factory=list)
    processing_time: Optional[float] = Field(None, ge=0.0)
    model_used: str = Field(..., description="LLM model used for generation")
    created_at: datetime = Field(default_factory=datetime.now)

class MedicalHistory(BaseModel):
    history_id: str = Field(..., description="Unique history record identifier")
    patient_id: str = Field(..., description="Associated patient ID")
    query_id: str = Field(..., description="Associated query ID")
    response_id: str = Field(..., description="Associated response ID")
    interaction_type: str = Field(default="consultation")
    outcome: Optional[str] = Field(None)
    follow_up_required: bool = Field(default=False)
    notes: Optional[str] = Field(None)
    created_at: datetime = Field(default_factory=datetime.now)

class CaveatRecord(BaseModel):
    caveat_id: str = Field(..., description="Unique caveat identifier")
    response_id: str = Field(..., description="Associated response ID")
    caveat_type: str = Field(..., description="Type of caveat")
    severity: str = Field(default="medium", pattern="^(low|medium|high)$")
    description: str = Field(..., min_length=1)
    recommendation: Optional[str] = Field(None)
    created_at: datetime = Field(default_factory=datetime.now) 