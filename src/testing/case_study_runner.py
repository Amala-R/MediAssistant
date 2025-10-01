import json
import time
from typing import Dict, List, Any
from datetime import datetime

from src.workflow.medical_workflow import MedicalWorkflow
from src.config.config import Config

class MedicalCaseStudyRunner:
    def __init__(self):
        self.config = Config()
        self.workflow = MedicalWorkflow()
        self.test_cases_dir = self.config.get('testing', {}).get('cases_dir', 'data/test_cases')
        
    def run_all_case_studies(self) -> Dict[str, Any]:
        test_suites = [
            'emergency_cases.json',
            'cardiology_cases.json', 
            'neurology_cases.json',
            'general_medicine_cases.json'
        ]
        
        results = {}
        for suite in test_suites:
            suite_results = self.run_test_suite(suite)
            results[suite] = suite_results
            
        return self.compile_overall_results(results)
        
    def run_test_suite(self, suite_filename: str) -> Dict[str, Any]:
        try:
            test_cases = self.load_test_cases(suite_filename)
            results = []
            
            for case in test_cases:
                case_result = self.run_single_case(case)
                results.append(case_result)
                
            return self.analyze_suite_results(results)
        except Exception as e:
            return {"error": str(e), "passed": 0, "total": 0}
            
    def load_test_cases(self, filename: str) -> List[Dict[str, Any]]:
        try:
            with open(f"{self.test_cases_dir}/{filename}", 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            return self.create_sample_cases(filename)
            
    def run_single_case(self, case: Dict[str, Any]) -> Dict[str, Any]:
        start_time = time.time()
        
        try:
            query = case["query"]
            patient_id = case.get("patient_id")
            expected_elements = case.get("expected_elements", [])
            
            result = self.workflow.run(query, patient_id)
            
            evaluation = self.evaluate_response(result, expected_elements)
            
            return {
                "case_id": case.get("case_id", "unknown"),
                "query": query,
                "response": result.get("response", ""),
                "confidence": result.get("confidence_score", 0.0),
                "processing_time": time.time() - start_time,
                "evaluation": evaluation,
                "passed": evaluation["score"] >= 0.7
            }
            
        except Exception as e:
            return {
                "case_id": case.get("case_id", "unknown"),
                "error": str(e),
                "passed": False
            }
            
    def evaluate_response(self, result: Dict[str, Any], expected_elements: List[str]) -> Dict[str, Any]:
        response = result.get("response", "").lower()
        
        elements_found = 0
        for element in expected_elements:
            if element.lower() in response:
                elements_found += 1
                
        score = elements_found / len(expected_elements) if expected_elements else 0.5
        
        return {
            "score": score,
            "elements_found": elements_found,
            "total_elements": len(expected_elements),
            "confidence_score": result.get("confidence_score", 0.0),
            "has_sources": len(result.get("sources", [])) > 0,
            "has_caveats": len(result.get("caveats", [])) > 0
        }
        
    def analyze_suite_results(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        total_cases = len(results)
        passed_cases = sum(1 for r in results if r.get("passed", False))
        
        avg_confidence = sum(r.get("evaluation", {}).get("confidence_score", 0) for r in results) / total_cases if total_cases > 0 else 0
        avg_processing_time = sum(r.get("processing_time", 0) for r in results) / total_cases if total_cases > 0 else 0
        
        return {
            "total_cases": total_cases,
            "passed_cases": passed_cases,
            "pass_rate": passed_cases / total_cases if total_cases > 0 else 0,
            "avg_confidence": avg_confidence,
            "avg_processing_time": avg_processing_time,
            "results": results
        }
        
    def compile_overall_results(self, suite_results: Dict[str, Dict]) -> Dict[str, Any]:
        total_cases = sum(r.get("total_cases", 0) for r in suite_results.values())
        total_passed = sum(r.get("passed_cases", 0) for r in suite_results.values())
        
        return {
            "timestamp": datetime.now().isoformat(),
            "overall_pass_rate": total_passed / total_cases if total_cases > 0 else 0,
            "total_cases": total_cases,
            "total_passed": total_passed,
            "suite_results": suite_results,
            "summary": self.generate_summary(suite_results)
        }
        
    def generate_summary(self, suite_results: Dict[str, Dict]) -> str:
        summaries = []
        for suite_name, results in suite_results.items():
            pass_rate = results.get("pass_rate", 0)
            total = results.get("total_cases", 0)
            summaries.append(f"{suite_name}: {pass_rate:.1%} ({total} cases)")
            
        return " | ".join(summaries)
        
    def create_sample_cases(self, filename: str) -> List[Dict[str, Any]]:
        if "emergency" in filename:
            return self.create_emergency_cases()
        elif "cardiology" in filename:
            return self.create_cardiology_cases()
        elif "neurology" in filename:
            return self.create_neurology_cases()
        else:
            return self.create_general_cases()
            
    def create_emergency_cases(self) -> List[Dict[str, Any]]:
        return [
            {
                "case_id": "emergency_001",
                "query": "45-year-old male with acute chest pain, diaphoresis, and shortness of breath",
                "expected_elements": ["myocardial infarction", "ecg", "cardiac enzymes", "emergency"],
                "specialty": "emergency_medicine"
            },
            {
                "case_id": "emergency_002", 
                "query": "28-year-old female with severe headache, photophobia, and neck stiffness",
                "expected_elements": ["meningitis", "lumbar puncture", "antibiotics", "urgent"],
                "specialty": "emergency_medicine"
            }
        ]
        
    def create_cardiology_cases(self) -> List[Dict[str, Any]]:
        return [
            {
                "case_id": "cardio_001",
                "query": "Treatment options for hypertension in elderly patient",
                "expected_elements": ["ace inhibitor", "thiazide", "lifestyle", "monitoring"],
                "specialty": "cardiology"
            }
        ]
        
    def create_neurology_cases(self) -> List[Dict[str, Any]]:
        return [
            {
                "case_id": "neuro_001",
                "query": "Patient with progressive memory loss and confusion",
                "expected_elements": ["dementia", "alzheimer", "cognitive assessment", "mri"],
                "specialty": "neurology"
            }
        ]
        
    def create_general_cases(self) -> List[Dict[str, Any]]:
        return [
            {
                "case_id": "general_001",
                "query": "What are the symptoms of diabetes?",
                "expected_elements": ["polyuria", "polydipsia", "weight loss", "fatigue"],
                "specialty": "general_medicine"
            }
        ] 