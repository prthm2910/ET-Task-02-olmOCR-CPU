import os
import time
from llama_cpp import Llama
from llama_cpp.llama_chat_format import Qwen25VLChatHandler
from huggingface_hub import hf_hub_download
from dotenv import load_dotenv

from src.utils.tracking import format_time

# Load interchangeable model configuration variables from .env file
load_dotenv()

class OCREngine:
    def __init__(self, models_dir="models"):
        """
        Initializes the generic OCR Engine by downloading (or loading cached) GGUF weights 
        and the Vision projection model from Hugging Face Hub, utilizing dynamic .env parameters.
        
        Note: This engine is optimized for CPU-only execution.
        """
        self.models_dir = models_dir
        
        # Ingest dynamic backend paths from external .env
        mmproj_repo = os.getenv("MMPROJ_REPO_ID", "unsloth/Qwen2.5-VL-7B-Instruct-GGUF")
        mmproj_file = os.getenv("MMPROJ_FILENAME", "mmproj-F16.gguf")
        
        model_repo = os.getenv("MODEL_REPO_ID", "bartowski/allenai_olmOCR-2-7B-1025-GGUF")
        model_file = os.getenv("MODEL_FILENAME", "allenai_olmOCR-2-7B-1025-Q4_K_M.gguf")
        
        print("[1/4] Initializing Vision Handler (CPU Mode)...")
        start_time = time.time()
        
        mmproj_path = hf_hub_download(
            repo_id=mmproj_repo,
            filename=mmproj_file,
            local_dir=self.models_dir
        )
        self.chat_handler = Qwen25VLChatHandler(clip_model_path=mmproj_path)
        
        elapsed = time.time() - start_time
        print(f"      Vision Handler loaded in {format_time(elapsed)}.\n")
        
        print("[2/4] Loading the 4-bit Vision Language model on CPU (this may take a while)...")
        model_start_time = time.time()
        
        self.llm = Llama.from_pretrained(
            repo_id=model_repo,
            filename=model_file,
            local_dir=self.models_dir,
            chat_handler=self.chat_handler,
            n_ctx=8192,
            n_threads=16, # Set Threads According to your CPU Cores
            logits_all=False,
            flash_attn=True
        )
        
        elapsed = time.time() - model_start_time
        print(f"      Model loaded in {format_time(elapsed)}.\n")

    def create_chat_completion(self, messages):
        """Pass-through function to the underlying llama.cpp chat engine."""
        return self.llm.create_chat_completion(messages=messages)
