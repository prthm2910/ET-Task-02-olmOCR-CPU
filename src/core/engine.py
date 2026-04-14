import os
import time
import logging
from llama_cpp import Llama
from llama_cpp.llama_chat_format import Qwen25VLChatHandler
from dotenv import load_dotenv

from src.utils.tracking import format_time
from src.utils.downloader import check_models, download_models

# Load interchangeable model configuration variables from .env file
load_dotenv()

logger = logging.getLogger(__name__)

class OCREngine:
    def __init__(self, models_dir="models"):
        """
        Initializes the generic OCR Engine by ensuring GGUF weights 
        and the Vision projection model are available locally.
        """
        self.models_dir = models_dir
        
        # 1. Ensure models are available
        exists, missing = check_models(self.models_dir)
        if not exists:
            logger.warning(f"Some models are missing: {missing}. Downloading now...")
            download_models(self.models_dir)
            
        # 2. Re-verify and get filenames (names might be dynamic from .env)
        from src.utils.downloader import get_model_config
        config = get_model_config()
        mmproj_path = os.path.join(self.models_dir, config["mmproj_file"])
        model_path = os.path.join(self.models_dir, config["model_file"])
        
        logger.info("[1/4] Initializing Vision Handler (CPU Mode)...")
        start_time = time.time()
        
        self.chat_handler = Qwen25VLChatHandler(clip_model_path=mmproj_path)
        
        elapsed = time.time() - start_time
        logger.info(f"      Vision Handler loaded in {format_time(elapsed)}.")
        
        logger.info("[2/4] Loading the 4-bit Vision Language model on CPU (this may take a while)...")
        model_start_time = time.time()
        
        self.llm = Llama(
            model_path=model_path,
            chat_handler=self.chat_handler,
            n_ctx=8192,
            n_threads=12, # Set Threads According to your CPU Cores
            logits_all=False,
        )
        # Note: In newer llama-cpp-python, from_pretrained is used for HF directly, 
        # but here we use a local path to the already downloaded file.
        
        elapsed = time.time() - model_start_time
        logger.info(f"      Model loaded in {format_time(elapsed)}.")

    def create_chat_completion(self, messages, response_format=None):
        """Pass-through function to the underlying llama.cpp chat engine."""
        return self.llm.create_chat_completion(messages=messages, response_format=response_format)
