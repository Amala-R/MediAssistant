import os
import torch
from transformers import (
    AutoTokenizer, AutoModelForCausalLM, TrainingArguments, Trainer,
    DataCollatorForLanguageModeling
)
from peft import LoraConfig, get_peft_model, TaskType
from datasets import Dataset
import json
from typing import Dict, List, Any

from src.config.config import Config
from configs.constants import LORA_CONFIG, TRAINING_CONFIG, BASE_MODELS

class MedicalLoRATrainer:
    def __init__(self, model_name: str = None):
        self.config = Config()
        self.model_name = model_name or self.config.get('training', {}).get('base_model', 'mistral')
        self.setup_model_and_tokenizer()
        
    def setup_model_and_tokenizer(self):
        model_path = BASE_MODELS[self.model_name]
        self.tokenizer = AutoTokenizer.from_pretrained(model_path)
        self.model = AutoModelForCausalLM.from_pretrained(
            model_path,
            torch_dtype=torch.float16,
            device_map=None
        )
        
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
            
        self.setup_lora_config()
        
    def setup_lora_config(self):
        lora_config = LoraConfig(
            r=LORA_CONFIG["r"],
            lora_alpha=LORA_CONFIG["lora_alpha"],
            target_modules=LORA_CONFIG["target_modules"],
            lora_dropout=LORA_CONFIG["lora_dropout"],
            bias=LORA_CONFIG["bias"],
            task_type=TaskType.CAUSAL_LM
        )
        self.model = get_peft_model(self.model, lora_config)
        
    def prepare_dataset(self, data_path: str) -> Dataset:
        with open(data_path, 'r') as f:
            data = json.load(f)
            
        formatted_data = []
        for item in data:
            text = self.format_medical_prompt(item)
            formatted_data.append({"text": text})
            
        return Dataset.from_list(formatted_data)
        
    def format_medical_prompt(self, item: Dict[str, Any]) -> str:
        instruction = item.get("instruction", "")
        input_text = item.get("input", "")
        output = item.get("output", "")
        
        if input_text:
            prompt = f"### Instruction:\n{instruction}\n\n### Input:\n{input_text}\n\n### Response:\n{output}"
        else:
            prompt = f"### Instruction:\n{instruction}\n\n### Response:\n{output}"
            
        return prompt
        
    def tokenize_function(self, examples):
        texts = examples["text"]
        
        # Ensure we're working with a list
        if not isinstance(texts, list):
            texts = [texts]
        
        # Tokenize the texts
        tokenized = self.tokenizer(
            texts,
            truncation=True,
            padding=True,
            max_length=TRAINING_CONFIG["max_length"],
            return_tensors=None
        )
        
        # Create labels for causal language modeling
        tokenized["labels"] = tokenized["input_ids"].copy()
        
        return tokenized
        
    def train(self, train_dataset_path: str, output_dir: str, specialty: str = None):
        dataset = self.prepare_dataset(train_dataset_path)
        
        # Remove any columns that might cause issues
        dataset = dataset.remove_columns([col for col in dataset.column_names if col != "text"])
        
        # Apply tokenization with proper batching
        tokenized_dataset = dataset.map(
            self.tokenize_function, 
            batched=True,
            remove_columns=["text"]
        )
        
        training_args = TrainingArguments(
            output_dir=output_dir,
            per_device_train_batch_size=TRAINING_CONFIG["batch_size"],
            gradient_accumulation_steps=TRAINING_CONFIG["gradient_accumulation_steps"],
            learning_rate=TRAINING_CONFIG["learning_rate"],
            num_train_epochs=TRAINING_CONFIG["num_epochs"],
            warmup_steps=TRAINING_CONFIG["warmup_steps"],
            logging_steps=10,
            save_steps=500,
            eval_strategy="no",
            save_total_limit=2,
            load_best_model_at_end=False,
            report_to=None,
            remove_unused_columns=False
        )
        
        data_collator = DataCollatorForLanguageModeling(
            tokenizer=self.tokenizer,
            mlm=False,
            return_tensors="pt"
        )
        
        trainer = Trainer(
            model=self.model,
            args=training_args,
            train_dataset=tokenized_dataset,
            data_collator=data_collator
        )
        
        trainer.train()
        trainer.save_model()
        
        if specialty:
            self.save_adapter_config(output_dir, specialty)
            
    def save_adapter_config(self, output_dir: str, specialty: str):
        config = {
            "specialty": specialty,
            "base_model": self.model_name,
            "lora_config": LORA_CONFIG,
            "training_config": TRAINING_CONFIG
        }
        
        config_path = os.path.join(output_dir, "adapter_config.json")
        with open(config_path, 'w') as f:
            json.dump(config, f, indent=2) 