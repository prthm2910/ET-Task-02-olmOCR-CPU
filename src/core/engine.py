import os
import time
from llama_cpp import Llama
from llama_cpp.llama_chat_format import Qwen25VLChatHandler
from huggingface_hub import hf_hub_download

from src.utils.tracking import format_time

class OlmOCREngine:
    def __init__(self, models_dir="models"):
        """
        Initializes the OCR Engine by downloading (or loading cached) GGUF weights 
        and the Vision projection model from Hugging Face Hub.
        
        Note: This engine is optimized for CPU-only execution.
        """
        self.models_dir = models_dir
        
        print("[1/4] Initializing Vision Handler (CPU Mode)...")
        start_time = time.time()
        
        mmproj_path = hf_hub_download(
            repo_id="unsloth/Qwen2.5-VL-7B-Instruct-GGUF",
            filename="mmproj-F16.gguf",
            local_dir=self.models_dir
        )
        self.chat_handler = Qwen25VLChatHandler(clip_model_path=mmproj_path)
        
        elapsed = time.time() - start_time
        print(f"      Vision Handler loaded in {format_time(elapsed)}.\n")
        
        print("[2/4] Loading the 4-bit Llama model on CPU (this may take a while)...")
        model_start_time = time.time()
        
        self.llm = Llama.from_pretrained(
            repo_id="bartowski/allenai_olmOCR-2-7B-1025-GGUF",
            filename="allenai_olmOCR-2-7B-1025-Q4_K_M.gguf",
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
