import yaml
import os
from pathlib import Path
from dotenv import load_dotenv

class Config:
    def __init__(self, config_path=None, env_path=None):
        self.config_path = config_path or Path(__file__).parent.parent.parent / 'configs' / 'config.yaml'
        self.env_path = env_path or Path(__file__).parent.parent.parent / '.env'
        self._load_config()
        self._load_env()

    def _load_config(self):
        with open(self.config_path, 'r') as f:
            self.config = yaml.safe_load(f)

    def _load_env(self):
        load_dotenv(self.env_path)

    def get(self, key, default=None):
        return self.config.get(key, default)

    def get_env(self, key, default=None):
        return os.getenv(key, default)

