import os
import logging
from huggingface_hub import hf_hub_download
from dotenv import load_dotenv

# Load .env to access repo IDs and filenames
load_dotenv()

logger = logging.getLogger(__name__)

def get_model_config():
    """Returns the current model configuration from environment variables or defaults."""
    return {
        "mmproj_repo": os.getenv("MMPROJ_REPO_ID", "unsloth/Qwen2.5-VL-7B-Instruct-GGUF"),
        "mmproj_file": os.getenv("MMPROJ_FILENAME", "mmproj-F16.gguf"),
        "model_repo": os.getenv("MODEL_REPO_ID", "bartowski/allenai_olmOCR-2-7B-1025-GGUF"),
        "model_file": os.getenv("MODEL_FILENAME", "allenai_olmOCR-2-7B-1025-Q4_K_M.gguf")
    }

def check_models(models_dir="models"):
    """
    Checks if the models directory exists and contains the required .gguf files.
    Returns (exists, missing_files)
    """
    config = get_model_config()
    required_files = [config["mmproj_file"], config["model_file"]]
    
    if not os.path.exists(models_dir):
        return False, required_files
    
    missing_files = []
    for f in required_files:
        if not os.path.exists(os.path.join(models_dir, f)):
            missing_files.append(f)
            
    return len(missing_files) == 0, missing_files

def download_models(models_dir="models"):
    """
    Downloads the required models from Hugging Face Hub.
    Returns the local paths to the downloaded files.
    """
    config = get_model_config()
    
    logger.info(f"--- Downloading Models to '{models_dir}' ---")
    
    mmproj_path = hf_hub_download(
        repo_id=config["mmproj_repo"],
        filename=config["mmproj_file"],
        local_dir=models_dir
    )
    
    model_path = hf_hub_download(
        repo_id=config["model_repo"],
        filename=config["model_file"],
        local_dir=models_dir
    )
    
    return mmproj_path, model_path
