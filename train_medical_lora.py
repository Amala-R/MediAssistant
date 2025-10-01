#!/usr/bin/env python3

import os
import sys
import argparse
from pathlib import Path

sys.path.append(str(Path(__file__).parent / "src"))

from src.training.dataset_collector import MedicalDatasetCollector
from configs.constants import MEDICAL_SPECIALTIES

def main():
    parser = argparse.ArgumentParser(description="Train Medical LoRA Adapters")
    parser.add_argument("--collect-data", action="store_true", help="Collect and prepare training datasets")
    parser.add_argument("--train-base", action="store_true", help="Train base medical LoRA adapter")
    parser.add_argument("--train-specialty", type=str, help="Train specialty-specific adapter")
    parser.add_argument("--model", type=str, default="mistral", choices=["mistral", "llama2", "meditron", "phi2", "tinyllama", "distilgpt2"])
    parser.add_argument("--output-dir", type=str, default="adapters", help="Output directory for adapters")
    
    args = parser.parse_args()
    
    if args.collect_data:
        collect_datasets()
    
    if args.train_base:
        train_base_adapter(args.model, args.output_dir)
        
    if args.train_specialty:
        if args.train_specialty not in MEDICAL_SPECIALTIES:
            print(f"Invalid specialty. Choose from: {', '.join(MEDICAL_SPECIALTIES)}")
            sys.exit(1)
        train_specialty_adapter(args.train_specialty, args.model, args.output_dir)

def collect_datasets():
    print("Collecting medical datasets...")
    collector = MedicalDatasetCollector()
    
    dataset = collector.collect_all_datasets()
    collector.create_specialty_datasets(dataset)
    
    print(f"Collected {len(dataset)} training examples")
    print("Datasets saved to data/training/")

def train_base_adapter(model_name: str, output_dir: str):
    print(f"Training base medical LoRA adapter with {model_name}...")
    
    from src.training.lora_trainer import MedicalLoRATrainer
    
    trainer = MedicalLoRATrainer(model_name)
    dataset_path = "data/training/medical_combined.json"
    adapter_output = os.path.join(output_dir, "medical_base")
    
    if not os.path.exists(dataset_path):
        print("Training dataset not found. Run with --collect-data first.")
        sys.exit(1)
    
    trainer.train(dataset_path, adapter_output)
    print(f"Base adapter saved to {adapter_output}")

def train_specialty_adapter(specialty: str, model_name: str, output_dir: str):
    print(f"Training {specialty} specialty adapter...")
    
    from src.training.lora_trainer import MedicalLoRATrainer
    
    trainer = MedicalLoRATrainer(model_name)
    dataset_path = f"data/training/{specialty}_dataset.json"
    adapter_output = os.path.join(output_dir, specialty)
    
    if not os.path.exists(dataset_path):
        print(f"{specialty} dataset not found. Run with --collect-data first.")
        sys.exit(1)
    
    trainer.train(dataset_path, adapter_output, specialty)
    print(f"{specialty} adapter saved to {adapter_output}")

if __name__ == "__main__":
    main() 