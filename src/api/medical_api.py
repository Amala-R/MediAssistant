from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import uvicorn
from pathlib import Path

from src.workflow.medical_workflow import MedicalWorkflow
from src.db.database_manager import DatabaseManager
from src.db.models import PatientData

app = FastAPI(title="Medical AI API", version="1.0.0")

class QueryRequest(BaseModel):
    query: str
    patient_id: Optional[str] = None
    consultation_type: Optional[str] = None
    patient_data: Optional[Dict[str, Any]] = None

class QueryResponse(BaseModel):
    success: bool
    response: Optional[str]
    confidence_score: float
    sources: List[Dict[str, Any]]
    caveats: List[Dict[str, Any]]
    requires_human_review: bool
    processing_time: Optional[float]
    query_type: Optional[str]
    medical_specialty: Optional[str]
    query_id: str
    error: Optional[str] = None

class PatientCreateRequest(BaseModel):
    age: int
    gender: str
    medical_history: Optional[str] = None
    medications: Optional[str] = None
    allergies: Optional[str] = None

class PatientCreateResponse(BaseModel):
    patient_id: str
    success: bool

class HealthResponse(BaseModel):
    status: str
    tools_count: int
    database_status: str

medical_workflow = MedicalWorkflow()
db_manager = DatabaseManager()

static_path = Path(__file__).parent.parent.parent / "static"
if static_path.exists():
    app.mount("/static", StaticFiles(directory=str(static_path)), name="static")

@app.get("/")
def serve_home():
    static_file = Path(__file__).parent.parent.parent / "static" / "index.html"
    if static_file.exists():
        return FileResponse(static_file)
    return {"message": "Medical AI Assistant API", "docs": "/docs"}

@app.get("/health", response_model=HealthResponse)
def health_check():
    return HealthResponse(
        status="healthy",
        tools_count=len(medical_workflow.get_available_tools()),
        database_status="connected"
    )

@app.post("/query", response_model=QueryResponse)
def process_medical_query(request: QueryRequest):
    try:
        if request.patient_data:
            patient_id = create_patient_from_data(request.patient_data)
            query_with_patient = request.patient_id or patient_id
        else:
            query_with_patient = request.patient_id
        
        result = medical_workflow.run(request.query, query_with_patient)
        
        print(f"Workflow result - success: {result.get('success')}, response length: {len(result.get('response', '')) if result.get('response') else 0}")
        if not result.get("success"):
            print(f"Workflow errors: {result.get('errors', [])}")
        
        return QueryResponse(
            success=result["success"],
            response=result.get("response"),
            confidence_score=result.get("confidence_score", 0.0),
            sources=result.get("sources", []),
            caveats=result.get("caveats", []),
            requires_human_review=result.get("requires_human_review", False),
            processing_time=result.get("processing_time"),
            query_type=result.get("query_type"),
            medical_specialty=result.get("medical_specialty"),
            query_id=result.get("query_id", ""),
            error=result.get("error")
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

def create_patient_from_data(patient_data: Dict[str, Any]) -> str:
    patient_id = generate_sequential_patient_id()
    patient = PatientData(
        patient_id=patient_id,
        age=int(patient_data.get('age', 0)),
        gender=patient_data.get('gender', 'other'),
        medical_conditions=[patient_data.get('medical_history', '')] if patient_data.get('medical_history') else [],
        medications=[patient_data.get('medications', '')] if patient_data.get('medications') else [],
        allergies=[patient_data.get('allergies', '')] if patient_data.get('allergies') else []
    )
    db_manager.create_patient(patient)
    return patient.patient_id

def generate_sequential_patient_id() -> str:
    try:
        with db_manager.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM patients")
            count = cursor.fetchone()[0]
            return f"P{count + 1:03d}"
    except Exception:
        import datetime
        return f"P{datetime.datetime.now().strftime('%H%M%S')}"

@app.post("/patient", response_model=PatientCreateResponse)
def create_patient(request: PatientCreateRequest):
    try:
        patient_id = create_patient_from_data(request.dict())
        return PatientCreateResponse(patient_id=patient_id, success=True)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/patient/{patient_id}")
def get_patient(patient_id: str):
    try:
        patient = db_manager.get_patient(patient_id)
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found")
        return {"success": True, "patient": patient.dict()}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/patient/{patient_id}")
def delete_patient(patient_id: str):
    try:
        success = db_manager.delete_patient_record(patient_id)
        if not success:
            raise HTTPException(status_code=404, detail="Patient not found")
        return {"success": True, "message": "Patient record deleted"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/patient/{patient_id}/history")
def get_patient_history(patient_id: str, limit: int = 10):
    try:
        history = db_manager.get_patient_history(patient_id, limit)
        return {"patient_id": patient_id, "history": history}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/tools")
def get_available_tools():
    return {"tools": medical_workflow.get_available_tools()}

def start_server():
    uvicorn.run(app, host="127.0.0.1", port=8080)

if __name__ == "__main__":
    start_server() 