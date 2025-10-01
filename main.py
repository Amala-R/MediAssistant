import os
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent / "src"))

from src.workflow.medical_workflow import MedicalWorkflow
from src.db.database_manager import DatabaseManager
from src.config.config import Config

def main():
    try:
        config = Config()
        db_manager = DatabaseManager()
        
        print("Medical AI Assistant - Healthcare Diagnosis & Treatment Recommendations")
        print("=" * 70)
        print("This AI system provides evidence-based medical information using real-time literature.")
        print("IMPORTANT: This is for educational purposes only. Always consult healthcare professionals.")
        print("=" * 70)
        
        print("Initializing medical workflow...")
        workflow = MedicalWorkflow()
        print("System ready!")
        
        while True:
            print("\n" + "-" * 50)
            query = input("\nEnter your medical query (or 'quit' to exit): ").strip()
            
            if query.lower() in ['quit', 'exit', 'q']:
                print("Thank you for using Medical AI Assistant.")
                break
            
            if not query:
                print("Please enter a valid medical query.")
                continue
            
            patient_id = input("Enter patient ID (optional, press Enter to skip): ").strip()
            patient_id = patient_id if patient_id else None
            
            print("\nProcessing your query...")
            print("   - Analyzing query type and medical specialty")
            print("   - Searching medical literature (PubMed)")
            print("   - Generating evidence-based response")
            print("   - Checking for caveats and warnings")
            print("   - Formatting final response")
            
            try:
                results = workflow.run(query, patient_id)
                display_results(results)
                
            except Exception as e:
                print(f"\nError processing query: {str(e)}")
                print("Please try again with a different query or check your configuration.")
    
    except KeyboardInterrupt:
        print("\n\nSession interrupted by user. Goodbye!")
    except Exception as e:
        print(f"\nSystem error: {str(e)}")
        print("Please check your configuration and try again.")

def display_results(results):
    print("\n" + "=" * 70)
    
    if not results.get('success'):
        print("QUERY PROCESSING FAILED")
        if results.get('error'):
            print(f"Error: {results['error']}")
        if results.get('errors'):
            for error in results['errors']:
                print(f"- {error}")
        return
    
    print("AI MEDICAL RESPONSE")
    print("=" * 70)
    response = results.get('response', 'No response generated')
    print(response)
    
    display_metadata(results)
    display_sources(results)
    display_caveats(results)
    display_warnings(results)
    
    print("\n" + "=" * 70)

def display_metadata(results):
    print(f"\nANALYSIS METADATA")
    print("-" * 30)
    confidence = results.get('confidence_score', 0.0)
    print(f"Confidence Score: {confidence:.1%}")
    
    if results.get('query_type'):
        print(f"Query Type: {results['query_type'].title()}")
    
    if results.get('medical_specialty'):
        print(f"Medical Specialty: {results['medical_specialty'].title()}")
    
    processing_time = results.get('processing_time')
    if processing_time:
        print(f"Processing Time: {processing_time:.2f} seconds")

def display_sources(results):
    sources = results.get('sources', [])
    if sources:
        print(f"\nSOURCES ({len(sources)} documents)")
        print("-" * 30)
        for i, source in enumerate(sources, 1):
            title = source.get('title', 'Unknown')
            source_name = source.get('source', 'Unknown')
            relevance = source.get('relevance_score', 0.0)
            print(f"{i}. {title}")
            print(f"   Source: {source_name} | Relevance: {relevance:.1%}")

def display_caveats(results):
    caveats = results.get('caveats', [])
    if caveats:
        print(f"\nIMPORTANT CAVEATS ({len(caveats)} warnings)")
        print("-" * 30)
        for i, caveat in enumerate(caveats, 1):
            severity = caveat.get('severity', 'medium').upper()
            description = caveat.get('description', '')
            print(f"{i}. [{severity}] {description}")
    
    if results.get('requires_human_review'):
        print(f"\nHUMAN REVIEW REQUIRED")
        print("-" * 30)
        print("This response requires review by a qualified healthcare professional")
        print("before making any medical decisions.")

def display_warnings(results):
    warnings = results.get('warnings', [])
    if warnings:
        print(f"\nSYSTEM WARNINGS")
        print("-" * 30)
        for warning in warnings:
            print(f"- {warning}")

def check_environment():
    required_vars = ['OPENAI_API_KEY']
    missing_vars = []
    
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        print("Missing required environment variables:")
        for var in missing_vars:
            print(f"   - {var}")
        print("\nPlease create a .env file with the required variables.")
        print("Example .env file:")
        print("OPENAI_API_KEY=your_openai_api_key_here")
        return False
    
    return True

if __name__ == "__main__":
    if check_environment():
        main()
    else:
        sys.exit(1)
