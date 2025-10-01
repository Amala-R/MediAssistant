const FORM_CONFIGS = {
    new_patient: {
        title: "New Patient Consultation",
        fields: [
            { name: "age", label: "Age (in years)", type: "number", min: 0, max: 150, required: true, placeholder: "Enter age in years" },
            { name: "gender", label: "Gender", type: "select", options: ["male", "female", "other"], required: true },
            { name: "chief_complaint", label: "Chief Complaint", type: "textarea", required: true, placeholder: "Primary reason for visit" },
            { name: "onset", label: "Onset (when did symptoms start?)", type: "text", required: false, placeholder: "e.g., 2 hours ago" },
            { name: "duration", label: "Duration", type: "text", required: false, placeholder: "e.g., intermittent for 2 hours" },
            { name: "severity", label: "Severity (1-10 scale)", type: "number", min: 1, max: 10, required: false, placeholder: "1=mild, 10=severe" },
            { name: "location", label: "Location/Radiation", type: "text", required: false, placeholder: "e.g., central chest radiating to left arm" },
            { name: "quality", label: "Quality/Character", type: "text", required: false, placeholder: "e.g., crushing, pressure-like" },
            { name: "aggravating_factors", label: "Aggravating Factors", type: "text", required: false, placeholder: "e.g., physical exertion" },
            { name: "relieving_factors", label: "Relieving Factors", type: "text", required: false, placeholder: "e.g., rest" },
            { name: "associated_symptoms", label: "Associated Symptoms", type: "textarea", required: false, placeholder: "e.g., sweating, nausea" },
            { name: "medical_history", label: "Past Medical History", type: "textarea", required: false, placeholder: "e.g., hypertension, diabetes type 2" },
            { name: "medications", label: "Current Medications", type: "textarea", required: false, placeholder: "e.g., metformin 500mg twice daily" },
            { name: "allergies", label: "Allergies", type: "text", required: false, placeholder: "e.g., penicillin" },
            { name: "family_history", label: "Family History", type: "textarea", required: false, placeholder: "e.g., father had heart attack at age 50" },
            { name: "social_history", label: "Social History (smoking, alcohol, etc.)", type: "textarea", required: false, placeholder: "e.g., smokes 1 pack per day for 20 years" }
        ]
    },
    follow_up: {
        title: "Existing Patient Follow-up",
        fields: [
            { name: "patient_id", label: "Patient ID", type: "text", required: true, placeholder: "e.g., P006" },
            { name: "follow_up_reason", label: "Reason for Follow-up", type: "textarea", required: true, placeholder: "e.g., blood pressure check and medication adjustment" },
            { name: "current_symptoms", label: "Current Symptoms/Concerns", type: "textarea", required: false, placeholder: "e.g., mild headaches in the morning" },
            { name: "treatment_response", label: "Response to Previous Treatment", type: "textarea", required: false, placeholder: "e.g., blood sugar well controlled with metformin" }
        ]
    },
    symptom_analysis: {
        title: "Symptom Analysis",
        fields: [
            { name: "symptoms", label: "Describe Symptoms", type: "textarea", required: true, placeholder: "e.g., severe headache with visual changes and neck stiffness for 6 hours" },
            { name: "patient_context", label: "Patient Context (age, gender, relevant history)", type: "textarea", required: true, placeholder: "e.g., 28-year-old female, no significant medical history" }
        ]
    },
    treatment_planning: {
        title: "Treatment Planning",
        fields: [
            { name: "diagnosis", label: "Primary Diagnosis", type: "text", required: true, placeholder: "e.g., type 2 diabetes mellitus" },
            { name: "patient_factors", label: "Patient Factors (age, comorbidities, etc.)", type: "textarea", required: true, placeholder: "e.g., 55-year-old male, BMI 32, mild kidney impairment" },
            { name: "treatment_goals", label: "Treatment Goals", type: "textarea", required: false, placeholder: "e.g., HbA1c target below 7%, weight loss of 10%" }
        ]
    },
    medication_review: {
        title: "Medication Review",
        fields: [
            { name: "patient_id", label: "Patient ID (optional)", type: "text", required: false, placeholder: "e.g., P006" },
            { name: "current_medications", label: "Current Medications", type: "textarea", required: true, placeholder: "e.g., warfarin 5mg daily, simvastatin 40mg nightly" },
            { name: "patient_conditions", label: "Patient Conditions", type: "textarea", required: true, placeholder: "e.g., atrial fibrillation, high cholesterol, GERD" },
            { name: "concerns", label: "Specific Concerns or Symptoms", type: "textarea", required: false, placeholder: "e.g., frequent bruising, muscle aches" }
        ]
    },
    patient_history: {
        title: "View Patient History",
        fields: [
            { name: "patient_id", label: "Patient ID", type: "text", required: true, placeholder: "e.g., P006" }
        ]
    },
    delete_patient: {
        title: "Delete Patient Record",
        fields: [
            { name: "patient_id", label: "Patient ID", type: "text", required: true, placeholder: "e.g., P006" },
            { name: "confirm_delete", label: "Type DELETE to confirm", type: "text", required: true, placeholder: "Type DELETE in capital letters" }
        ]
    }
};

const CONSULTATION_OPTIONS = [
    { id: "new_patient", name: "New Patient Consultation" },
    { id: "follow_up", name: "Existing Patient Follow-up" },
    { id: "symptom_analysis", name: "Symptom Analysis" },
    { id: "treatment_planning", name: "Treatment Planning" },
    { id: "medication_review", name: "Medication Review" },
    { id: "patient_history", name: "View Patient History" },
    { id: "delete_patient", name: "Delete Patient Record" }
]; 