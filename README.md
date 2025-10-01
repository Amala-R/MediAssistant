# Medical AI Assistant

A medical diagnosis and treatment recommendation system built with LoRA training and fine-tuning, LangGraph, RAG, and real-time medical literature integration.

## Features

### Core Capabilities
- LoRA Fine-Tuned Medical LLM: Specialized medical reasoning with efficient fine-tuning
- Multi-Specialty Adapters: Cardiology, Neurology, Oncology, Emergency Medicine adapters
- Evidence-Based Medical Analysis: Provides medical insights based on current literature from PubMed
- Real-Time Data Integration: Fetches latest medical research and clinical studies
- Multi-Modal Query Processing: Handles diagnosis, treatment, symptoms, and medication queries
- Medical Specialty Recognition: Automatically identifies relevant medical specialties
- Confidence Scoring: Provides confidence levels for all responses
- Caveat System: Identifies contradictory information, outdated sources, and insufficient evidence
- Patient History Tracking: Maintains medical history and consultation records

### Technical Architecture
- LoRA Fine-Tuning: Efficient medical domain adaptation with 90% fewer parameters
- LangGraph Workflow: Proper state machine with conditional edges and routing
- RAG System: Advanced retrieval with FAISS vector store and semantic search
- Dynamic Adapter Selection: Automatic specialty-specific model loading
- Medical Dataset Collection: Automated collection from MedQA, PubMedQA, MedMCQA
- Case Study Testing: Comprehensive medical scenario validation
- SQLite Database: Comprehensive schema for patients, queries, documents, and history
- PubMed Integration: Real-time medical literature fetching and processing
- Modular Design: Clean, maintainable code with proper separation of concerns

## Quick Start

1. Install dependencies
   ```bash
   pip install -r requirements.txt
   ```

2. Create `.env` file
   ```bash
   OPENAI_API_KEY=your_openai_api_key_here
   ```

3. Create directories
   ```bash
   mkdir data logs adapters
   ```

4. Initialize the system
   ```bash
   python setup_medical_system.py
   ```

5. Run the healthcare interface (CLI)
   ```bash
   python healthcare_interface.py
   ```

6. Or run the web interface
   ```bash
   python run_server.py
   ```
   Then open your browser to `http://localhost:8080`

## Web Interface

The system includes a modern, responsive web UI for healthcare professionals.

### Starting the Web Interface

```bash
python run_server.py
```

Access the interface at: `http://localhost:8080`

### Features

- Modern responsive design with card-based navigation
- Dynamic form generation for all 8 consultation types
- Real-time AI analysis with loading indicators
- Formatted results display with confidence scores
- Evidence source citations
- Clinical caveats and warnings
- Patient history viewing
- Keyboard navigation support (Enter key)

### Available Options

1. New Patient Consultation
2. Existing Patient Follow-up
3. Symptom Analysis
4. Treatment Planning
5. Medication Review
6. View Patient History
7. Delete Patient Record

## Testing the System

### Running the Healthcare Interface

```bash
python healthcare_interface.py
```

The interface provides 8 options for different medical workflows. Below are detailed test scenarios for each option.

### Option 1: New Patient Consultation

Test a complete patient intake with comprehensive medical history.

**Input Data:**
```
Select option: 1

Patient Demographics:
Age: 45
Gender: M

Presenting Symptoms:
Chief complaint: chest pain and shortness of breath
Onset: 2 hours ago
Duration: intermittent for 2 hours
Severity: 7
Location: central chest radiating to left arm
Quality: crushing, pressure-like
Aggravating factors: physical exertion
Relieving factors: rest
Associated symptoms: sweating, nausea

Medical History:
Past medical history: hypertension, diabetes type 2
Current medications: metformin 500mg twice daily, lisinopril 10mg daily
Allergies: penicillin
Family history: father had heart attack at age 50
Social history: smokes 1 pack per day for 20 years
```

**Expected Output:**
- AI generates differential diagnoses considering cardiac risk factors
- Treatment recommendations with medication considerations
- Specialty identified as cardiology
- Confidence score and evidence sources provided
- Clinical caveats about urgency and further testing

### Option 2: Existing Patient Follow-up

Test patient continuity of care and treatment monitoring.

**Input Data:**
```
Select option: 2

Patient ID: P006
Reason for follow-up: blood pressure check and medication adjustment
Current symptoms: mild headaches in the morning, feeling dizzy when standing
Response to previous treatment: blood sugar well controlled with metformin, but BP still elevated
```

**Expected Output:**
- System retrieves previous consultation history for P006
- Analysis considers ongoing medications and conditions
- Recommendations for BP medication adjustment
- Monitoring suggestions for side effects
- Follow-up care instructions

### Option 3: Symptom Analysis

Test differential diagnosis generation from symptom presentation.

**Input Data:**
```
Select option: 3

Describe symptoms: severe headache with visual changes and neck stiffness for 6 hours
Patient context: 28-year-old female, no significant medical history, recently started birth control pills
```

**Expected Output:**
- Differential diagnoses including migraine, meningitis, intracranial hemorrhage
- Red flag identification for serious conditions
- Urgency assessment with recommendation for immediate evaluation
- Specialty identified as neurology
- Consideration of medication side effects from birth control

### Option 4: Treatment Planning

Test comprehensive treatment plan development.

**Input Data:**
```
Select option: 4

Primary diagnosis: type 2 diabetes mellitus
Patient factors: 55-year-old male, BMI 32, mild kidney impairment, works night shifts
Treatment goals: HbA1c target below 7%, weight loss of 10%, lifestyle modification
```

**Expected Output:**
- Evidence-based medication recommendations considering kidney function
- Lifestyle modification strategies for shift worker
- Monitoring plan for HbA1c and kidney function
- Specialist referral suggestions
- Patient education recommendations

### Option 5: Medication Review

Test drug interaction and side effect analysis (optionally linked to patient record).

**Input Data:**
```
Select option: 5

Patient ID (optional): P006  (or press Enter to skip)
Current medications: warfarin 5mg daily, simvastatin 40mg nightly, omeprazole 20mg daily, ibuprofen 400mg as needed
Patient conditions: atrial fibrillation, high cholesterol, GERD, arthritis
Specific concerns: frequent bruising, muscle aches, stomach upset
```

**Expected Output:**
- Drug interaction analysis (warfarin-ibuprofen interaction identified)
- Side effect correlation (simvastatin and muscle aches)
- Alternative medication suggestions
- Safety recommendations
- Monitoring parameters

### Option 6: View Patient History

Test patient record retrieval and display.

**Input Data:**
```
Select option: 6

Patient ID: P006
```

**Expected Output:**
- List of all previous consultations for P006
- Query timestamps and confidence scores
- Brief summary of each consultation
- Chronological ordering (most recent first)

### Option 7: Delete Patient Record

Test data management and privacy controls.

**Input Data:**
```
Select option: 7

Patient ID: P006
Confirmation: DELETE
Re-confirmation: P006
```

**Expected Output:**
- Deletion warning displayed
- Confirmation required twice for safety
- Complete removal of patient data
- Associated queries, responses, and history deleted
- Success or failure message

### Option 8: Exit

```
Select option: 8
```

Alternative: Press `Ctrl+C` at any time to exit the interface.

## System Validation

After running test scenarios, verify:

1. All consultations generate appropriate responses
2. Patient history is properly saved and retrievable
3. Confidence scores reflect evidence quality
4. Clinical caveats identify important warnings
5. Specialty detection is accurate
6. Drug interactions are properly identified
7. Medical history persists across sessions

## LoRA Training

### Local Training (CPU)
```bash
python train_medical_lora.py --collect-data
python train_medical_lora.py --train-base --model tinyllama
```

### GPU Training (Google Colab)
1. Upload `Medical_LoRA_Training_Colab.ipynb` to Google Colab
2. Set Runtime > Change runtime type > GPU (T4)
3. Upload your `medical_combined.json` training data
4. Run all cells to train on GPU
5. Download `adapter_model.safetensors` and `adapter_config.json`
6. Place files in local `adapters/medical_base/` directory

### Configuration
Set `lora.enabled: true` in config.yaml to use trained models.

## System Architecture

### Workflow Pipeline
```
Query Input → Query Analysis → Patient Context Retrieval → Multi-Source Retrieval → 
Diagnosis/Treatment Processing → LLM Generation → Caveat Checking → Output Formatting
```

### State Management
The system uses Pydantic models for type-safe state management through the LangGraph workflow, ensuring data consistency and proper state transitions.

## Configuration

Edit `configs/config.yaml`:

```yaml
lora:
  enabled: false
  fallback_to_openai: true

workflow:
  enable_caveats: true
  confidence_threshold: 0.6

caveats:
  outdated_threshold_days: 730
  min_sources_required: 2
```

## API Usage

### Start API Server
```bash
python run_server.py
```

The server will be available at `http://localhost:8080` with interactive Swagger API documentation at `http://localhost:8080/docs`.

### Example Request
```bash
curl -X POST http://localhost:8080/query \
  -H "Content-Type: application/json" \
  -d '{"query": "45-year-old male with chest pain", "patient_id": "P001"}'
```

## Troubleshooting

### Common Issues

**Issue:** "No response generated"
- Check OpenAI API key is set in .env file
- Verify internet connectivity for PubMed API
- Ensure database is initialized (run setup_medical_system.py)

**Issue:** "No history found for patient"
- Verify patient ID exists and consultations completed successfully
- Check database file exists in data/medassist.db
- Ensure patient_id was provided during consultation

**Issue:** LoRA models not loading
- Verify adapter files exist in adapters/ directory
- Check config.yaml has lora.enabled: true
- Ensure compatible model versions

## Medical Disclaimer

This system is for educational and research purposes only. All clinical decisions must be made by qualified healthcare professionals. The AI-generated recommendations should not replace professional medical advice, diagnosis, or treatment. Always seek immediate medical attention for urgent symptoms. 