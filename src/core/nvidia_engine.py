import os
import requests
import base64
import logging
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

class NvidiaEngine:
    def __init__(self, model_name=None):
        self.api_key = os.getenv("NVIDIA_API_KEY")
        self.model_name = model_name or os.getenv("NVIDIA_MODEL_NAME")
        self.invoke_url = os.getenv("NVIDIA_INVOKE_URL")
        logger.debug(f"NvidiaEngine initialized: model={self.model_name}, url={self.invoke_url}")

        if not self.api_key:
            raise ValueError("NVIDIA_API_KEY not found in environment variables.")

    def create_chat_completion(self, messages, response_format=None):
        """
        Sends a request to NVIDIA's NIM API following the OpenAI specification.
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Accept": "application/json"
        }
        
        # Adjust messages if needed (e.g. ensuring base64 format is correct)
        payload = {
            "model": self.model_name,
            "messages": messages,
            "max_tokens": 4096,
            "temperature": 0.2,
            "top_p": 0.7
        }
        
        if response_format:
            payload["response_format"] = response_format
        
        response = requests.post(self.invoke_url, headers=headers, json=payload)
        
        if response.status_code != 200:
            raise Exception(f"NVIDIA API Error: {response.status_code} - {response.text}")
            
        return response.json()
