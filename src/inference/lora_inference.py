import os
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import PeftModel
from typing import Dict, Any, Optional

from src.config.config import Config
from configs.constants import BASE_MODELS, MEDICAL_SPECIALTIES

class MedicalLoRAInference:
    def __init__(self):
        self.config = Config()
        self.base_model_name = self.config.get('training', {}).get('base_model', 'tinyllama')
        self.adapters_dir = self.config.get('training', {}).get('adapters_dir', 'adapters')
        self.current_adapter = None
        self.device = self._get_device()
        self.setup_base_model()
        
    def _get_device(self):
        if torch.cuda.is_available():
            return "cuda"
        return "cpu"
        
    def setup_base_model(self):
        model_path = BASE_MODELS.get(self.base_model_name)
        if not model_path:
            raise ValueError(f"Unknown base model: {self.base_model_name}")
        
        print(f"Loading model: {model_path} on {self.device}")
        
        self.tokenizer = AutoTokenizer.from_pretrained(
            model_path,
            trust_remote_code=True
        )
        
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        
        if self.device == "cpu":
            self.base_model = AutoModelForCausalLM.from_pretrained(
                model_path,
                dtype=torch.float32,
                trust_remote_code=True,
                low_cpu_mem_usage=True,
                device_map=None
            )
            self.base_model = self.base_model.to(self.device)
        else:
            self.base_model = AutoModelForCausalLM.from_pretrained(
                model_path,
                dtype=torch.float16,
                device_map="auto",
                trust_remote_code=True
            )
        
        self.model = self.base_model
        print("Model loaded successfully")
            
    def load_adapter(self, specialty: str) -> bool:
        if specialty == self.current_adapter:
            return True
            
        adapter_path = os.path.join(self.adapters_dir, specialty)
        
        if not os.path.exists(adapter_path):
            return False
            
        try:
            if self.current_adapter:
                self.model = self.base_model
                
            self.model = PeftModel.from_pretrained(
                self.base_model,
                adapter_path,
                is_trainable=False
            )
            self.current_adapter = specialty
            return True
        except Exception as e:
            print(f"Adapter load failed: {str(e)}")
            return False
            
    def generate_response(self, prompt: str, specialty: str = None, max_length: int = 512) -> Dict[str, Any]:
        if specialty and specialty in MEDICAL_SPECIALTIES:
            adapter_loaded = self.load_adapter(specialty)
            if not adapter_loaded:
                specialty = "medical_base"
                self.load_adapter(specialty)
        
        formatted_prompt = self._format_prompt(prompt)
        
        inputs = self.tokenizer(
            formatted_prompt,
            return_tensors="pt",
            truncation=True,
            max_length=2048
        ).to(self.device)
        
        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=max_length,
                temperature=0.1,
                do_sample=True,
                pad_token_id=self.tokenizer.eos_token_id,
                eos_token_id=self.tokenizer.eos_token_id
            )
        
        response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
        response = self._extract_response(response, formatted_prompt)
        
        return {
            "response": response,
            "specialty": specialty or "general",
            "adapter_used": self.current_adapter,
            "model": self.base_model_name
        }
        
    def _format_prompt(self, prompt: str) -> str:
        return f"### Instruction:\nAs a medical AI assistant, provide accurate and evidence-based medical information.\n\n### Input:\n{prompt}\n\n### Response:\n"
        
    def _extract_response(self, full_response: str, prompt: str) -> str:
        if "### Response:" in full_response:
            return full_response.split("### Response:")[-1].strip()
        return full_response[len(prompt):].strip()
        
    def get_available_adapters(self) -> list:
        if not os.path.exists(self.adapters_dir):
            return []
            
        adapters = []
        for item in os.listdir(self.adapters_dir):
            adapter_path = os.path.join(self.adapters_dir, item)
            if os.path.isdir(adapter_path) and os.path.exists(os.path.join(adapter_path, "adapter_config.json")):
                adapters.append(item)
                
        return adapters 