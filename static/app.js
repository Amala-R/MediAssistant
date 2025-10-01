let currentConsultationType = null;

document.addEventListener('DOMContentLoaded', () => {
    initializeOptionsGrid();
    setupKeyboardSupport();
});

function initializeOptionsGrid() {
    const grid = document.getElementById('options-grid');
    CONSULTATION_OPTIONS.forEach(option => {
        const card = createOptionCard(option);
        grid.appendChild(card);
    });
}

function createOptionCard(option) {
    const card = document.createElement('div');
    card.className = 'option-card';
    card.innerHTML = `<h3>${option.name}</h3>`;
    card.onclick = () => selectOption(option.id);
    return card;
}

function selectOption(optionId) {
    currentConsultationType = optionId;
    const config = FORM_CONFIGS[optionId];
    
    document.getElementById('form-title').textContent = config.title;
    generateForm(config.fields);
    showPage('form-page');
}

function generateForm(fields) {
    const container = document.getElementById('form-fields');
    container.innerHTML = '';
    
    fields.forEach(field => {
        const fieldGroup = createFormField(field);
        container.appendChild(fieldGroup);
    });
}

function createFormField(field) {
    const group = document.createElement('div');
    group.className = 'form-group';
    
    const label = document.createElement('label');
    label.textContent = field.label;
    if (field.required) label.classList.add('required');
    
    const input = createInputElement(field);
    
    group.appendChild(label);
    group.appendChild(input);
    
    return group;
}

function createInputElement(field) {
    let input;
    
    if (field.type === 'textarea') {
        input = document.createElement('textarea');
        input.rows = 3;
    } else if (field.type === 'select') {
        input = document.createElement('select');
        field.options.forEach(opt => {
            const option = document.createElement('option');
            option.value = opt;
            option.textContent = opt.charAt(0).toUpperCase() + opt.slice(1);
            input.appendChild(option);
        });
    } else {
        input = document.createElement('input');
        input.type = field.type;
        if (field.min !== undefined) input.min = field.min;
        if (field.max !== undefined) input.max = field.max;
    }
    
    input.name = field.name;
    input.required = field.required;
    if (field.placeholder) input.placeholder = field.placeholder;
    
    return input;
}

function setupKeyboardSupport() {
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && e.target.tagName !== 'TEXTAREA') {
            const form = document.getElementById('consultation-form');
            if (form && document.getElementById('form-page').classList.contains('active')) {
                e.preventDefault();
                form.requestSubmit();
            }
        }
    });
}

async function handleSubmit(event) {
    event.preventDefault();
    
    const formData = new FormData(event.target);
    const data = Object.fromEntries(formData.entries());
    
    if (!validateFormData(data)) return;
    
    showLoading(true);
    
    try {
        const result = await processConsultation(data);
        displayResults(result);
        showPage('results-page');
    } catch (error) {
        alert(`Error: ${error.message}`);
    } finally {
        showLoading(false);
    }
}

function validateFormData(data) {
    if (currentConsultationType === 'delete_patient') {
        if (data.confirm_delete !== 'DELETE') {
            alert('Please type DELETE to confirm deletion');
            return false;
        }
    }
    return true;
}

async function processConsultation(data) {
    const handlers = {
        new_patient: handleNewPatient,
        follow_up: handleFollowUp,
        symptom_analysis: handleSymptomAnalysis,
        treatment_planning: handleTreatmentPlanning,
        medication_review: handleMedicationReview,
        patient_history: handlePatientHistory,
        delete_patient: handleDeletePatient
    };
    
    const handler = handlers[currentConsultationType];
    return await handler(data);
}

async function handleNewPatient(data) {
    const query = buildNewPatientQuery(data);
    const patientData = {
        age: data.age,
        gender: data.gender,
        medical_history: data.medical_history,
        medications: data.medications,
        allergies: data.allergies
    };
    
    return await apiCall('/query', {
        query: query,
        consultation_type: 'new_patient',
        patient_data: patientData
    });
}

function buildNewPatientQuery(data) {
    const parts = [];
    parts.push(`${data.age}-year-old ${data.gender} patient`);
    parts.push(`presents with ${data.chief_complaint}`);
    
    const details = [];
    if (data.onset) details.push(`onset: ${data.onset}`);
    if (data.duration) details.push(`duration: ${data.duration}`);
    if (data.severity) details.push(`severity: ${data.severity}/10`);
    if (data.location) details.push(`location: ${data.location}`);
    if (data.quality) details.push(`quality: ${data.quality}`);
    if (data.aggravating_factors) details.push(`aggravating factors: ${data.aggravating_factors}`);
    if (data.relieving_factors) details.push(`relieving factors: ${data.relieving_factors}`);
    if (data.associated_symptoms) details.push(`associated symptoms: ${data.associated_symptoms}`);
    
    if (details.length > 0) {
        parts.push(`Symptom characteristics: ${details.join(', ')}`);
    }
    
    if (data.medical_history) parts.push(`Past medical history: ${data.medical_history}`);
    if (data.medications) parts.push(`Current medications: ${data.medications}`);
    if (data.allergies) parts.push(`Allergies: ${data.allergies}`);
    if (data.family_history) parts.push(`Family history: ${data.family_history}`);
    if (data.social_history) parts.push(`Social history: ${data.social_history}`);
    
    parts.push('Please provide differential diagnoses and treatment recommendations.');
    
    return parts.join('. ');
}

async function handleFollowUp(data) {
    const query = `Follow-up for patient ${data.patient_id}. Reason: ${data.follow_up_reason}. ${data.current_symptoms ? `Current symptoms: ${data.current_symptoms}.` : ''} ${data.treatment_response ? `Treatment response: ${data.treatment_response}.` : ''} Please assess progress and adjust treatment plan as needed.`;
    
    return await apiCall('/query', {
        query: query,
        patient_id: data.patient_id,
        consultation_type: 'follow_up'
    });
}

async function handleSymptomAnalysis(data) {
    const query = `Symptom analysis for ${data.patient_context}. Symptoms: ${data.symptoms}. Please provide differential diagnoses based on symptom presentation.`;
    
    return await apiCall('/query', {
        query: query,
        consultation_type: 'symptom_analysis'
    });
}

async function handleTreatmentPlanning(data) {
    const query = `Treatment planning for ${data.diagnosis}. Patient factors: ${data.patient_factors}. ${data.treatment_goals ? `Treatment goals: ${data.treatment_goals}.` : ''} Please recommend evidence-based treatment options.`;
    
    return await apiCall('/query', {
        query: query,
        consultation_type: 'treatment_planning'
    });
}

async function handleMedicationReview(data) {
    const query = `Medication review. Current medications: ${data.current_medications}. Patient conditions: ${data.patient_conditions}. ${data.concerns ? `Concerns: ${data.concerns}.` : ''} Please assess for interactions, side effects, and optimization opportunities.`;
    
    return await apiCall('/query', {
        query: query,
        patient_id: data.patient_id || null,
        consultation_type: 'medication_review'
    });
}

async function handlePatientHistory(data) {
    const response = await fetch(`/patient/${data.patient_id}/history`);
    if (!response.ok) throw new Error('Failed to retrieve patient history');
    return await response.json();
}

async function handleDeletePatient(data) {
    const response = await fetch(`/patient/${data.patient_id}`, { method: 'DELETE' });
    if (!response.ok) throw new Error('Failed to delete patient record');
    return await response.json();
}

async function apiCall(endpoint, body) {
    const response = await fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
    });
    
    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Request failed');
    }
    
    const result = await response.json();
    console.log('API Response:', result);
    return result;
}

function displayResults(result) {
    const container = document.getElementById('results-content');
    
    if (currentConsultationType === 'patient_history') {
        container.innerHTML = formatPatientHistory(result);
    } else if (currentConsultationType === 'delete_patient') {
        container.innerHTML = formatDeletionResult(result);
    } else {
        container.innerHTML = formatQueryResult(result);
    }
}

function formatQueryResult(result) {
    if (!result.success) {
        let errorMsg = result.error || 'Unknown error occurred';
        if (result.errors && result.errors.length > 0) {
            errorMsg = result.errors.join(', ');
        }
        return `<div class="error-box"><h3>Analysis Failed</h3><p>${errorMsg}</p></div>`;
    }
    
    if (!result.response || result.response === 'No response generated') {
        return `<div class="error-box"><h3>No Response</h3><p>The system did not generate a response. Please try again or contact support.</p></div>`;
    }
    
    let html = '<div class="results-box">';
    html += '<h2>Clinical AI Analysis Results</h2>';
    
    html += '<div class="result-section">';
    html += '<h3>AI Clinical Analysis</h3>';
    html += `<div class="analysis-text">${formatText(result.response)}</div>`;
    html += '</div>';
    
    html += '<div class="result-section metadata">';
    html += '<h3>Analysis Metadata</h3>';
    html += `<div class="metadata-grid">`;
    html += `<div class="metadata-item"><strong>Confidence Score:</strong> ${formatConfidence(result.confidence_score)}</div>`;
    if (result.query_type) html += `<div class="metadata-item"><strong>Query Type:</strong> ${result.query_type}</div>`;
    if (result.medical_specialty) html += `<div class="metadata-item"><strong>Medical Specialty:</strong> ${result.medical_specialty}</div>`;
    if (result.processing_time) html += `<div class="metadata-item"><strong>Processing Time:</strong> ${result.processing_time.toFixed(2)}s</div>`;
    html += `</div></div>`;
    
    if (result.sources && result.sources.length > 0) {
        html += formatSources(result.sources);
    }
    
    if (result.caveats && result.caveats.length > 0) {
        html += formatCaveats(result.caveats);
    }
    
    if (result.requires_human_review) {
        html += '<div class="warning-box">';
        html += '<h3>Human Review Required</h3>';
        html += '<p>This analysis requires review by a qualified healthcare professional before making any clinical decisions.</p>';
        html += '</div>';
    }
    
    html += '<div class="disclaimer-box">';
    html += '<p><strong>Medical Disclaimer:</strong> This AI analysis is for educational and research purposes only. Always consult qualified healthcare professionals for medical decisions.</p>';
    html += '</div>';
    
    html += '</div>';
    return html;
}

function formatPatientHistory(result) {
    let html = '<div class="results-box">';
    html += `<h2>Patient History: ${result.patient_id}</h2>`;
    
    if (!result.history || result.history.length === 0) {
        html += '<p>No history found for this patient.</p>';
    } else {
        html += '<div class="history-list">';
        result.history.forEach((record, index) => {
            html += '<div class="history-item">';
            html += `<h4>Consultation ${index + 1}</h4>`;
            html += `<p class="date"><strong>Date:</strong> ${record.created_at}</p>`;
            html += `<p><strong>Query:</strong> ${record.query_text}</p>`;
            html += `<p><strong>Response:</strong> ${record.response_text.substring(0, 200)}...</p>`;
            if (record.confidence_score) html += `<p><strong>Confidence:</strong> ${formatConfidence(record.confidence_score)}</p>`;
            html += '</div>';
        });
        html += '</div>';
    }
    
    html += '</div>';
    return html;
}

function formatDeletionResult(result) {
    return `
        <div class="results-box">
            <h2>Patient Record Deleted</h2>
            <p class="success-message">${result.message || 'Patient record successfully deleted.'}</p>
            <p>All associated medical history, consultations, and data have been removed.</p>
        </div>
    `;
}

function formatSources(sources) {
    let html = '<div class="result-section">';
    html += `<h3>Evidence Sources (${sources.length} documents)</h3>`;
    html += '<div class="sources-list">';
    sources.slice(0, 5).forEach((source, index) => {
        html += '<div class="source-item">';
        html += `<strong>${index + 1}. ${source.title}</strong><br>`;
        html += `<span class="source-meta">Source: ${source.source} | Relevance: ${formatConfidence(source.relevance_score)}</span>`;
        html += '</div>';
    });
    html += '</div></div>';
    return html;
}

function formatCaveats(caveats) {
    let html = '<div class="result-section caveats">';
    html += `<h3>Clinical Caveats (${caveats.length} warnings)</h3>`;
    html += '<div class="caveats-list">';
    caveats.forEach((caveat, index) => {
        const severity = (caveat.severity || 'medium').toUpperCase();
        html += `<div class="caveat-item severity-${caveat.severity || 'medium'}">`;
        html += `<strong>${index + 1}. [${severity}]</strong> ${caveat.description}`;
        html += '</div>';
    });
    html += '</div></div>';
    return html;
}

function formatConfidence(score) {
    const percentage = (score * 100).toFixed(1);
    return `${percentage}%`;
}

function formatText(text) {
    return text.replace(/\n/g, '<br>');
}

function showPage(pageId) {
    document.querySelectorAll('.page').forEach(page => {
        page.classList.remove('active');
    });
    document.getElementById(pageId).classList.add('active');
    
    if (pageId === 'form-page') {
        const firstInput = document.querySelector('#form-fields input, #form-fields textarea, #form-fields select');
        if (firstInput) firstInput.focus();
    }
}

function showLandingPage() {
    showPage('landing-page');
    document.getElementById('consultation-form').reset();
    currentConsultationType = null;
}

function showLoading(show) {
    document.getElementById('loading-overlay').style.display = show ? 'flex' : 'none';
} 