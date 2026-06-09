import sys
import os
import time
import logging
import json
from pathlib import Path
import markdownify
import argparse
from typing import Any

# Need to ensure the root directory is in the path to import src modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.engine import OCREngine
from src.core.inference import run_ocr_inference
from src.core.schemas import PhotoFormSchema, HealthFormSchema, GeneralExtractionSchema
from src.utils.image import encode_image
from src.utils.tracking import ResourceMonitor
from src.utils.exporter import export_to_docx
from src.utils.prompts import get_photo_form_prompt, get_health_form_prompt, get_general_prompt
from src.utils.logger import setup_logger

# Initialize global logging configuration
setup_logger()
logger = logging.getLogger(__name__)

def main():
    """
    Main orchestration function for running local olmOCR inference.
    """
    parser = argparse.ArgumentParser(description="olmOCR CLI - OCR Digitization Tool")
    parser.add_argument("image_path", nargs="?", default=r"data/input/Photo_Form/Photo_Form_001.png", help="Path to the image file")
    parser.add_argument("--mode", choices=["Photo_Form", "Health_Form", "General"], default="Photo_Form", help="Processing mode (default: Photo_Form)")
    args = parser.parse_args()

    image_path_str = args.image_path
    mode = args.mode

    logger.info("--- Starting olmOCR Script (CPU Mode) ---")
    logger.info(f"Mode: {mode}")
    
    # 1. Validate Input
    image_path = Path(image_path_str)
    if not image_path.exists():
        logger.error(f"Could not find image at '{image_path_str}'. Exiting.")
        sys.exit(1)
        
    global_start_time = time.time()
    
    # 2. Start Background Tracking
    monitor = ResourceMonitor()
    monitor.start()
    
    # 3. Initialize the Engine
    engine = OCREngine(models_dir="models")
    
    # 4. Prepare the Image
    logger.info(f"[3/4] Encoding target image: '{image_path_str}'...")
    image_uri = encode_image(image_path_str)
    
    # 5. Determine Prompt and Schema
    if mode == "Photo_Form":
        prompt_text = get_photo_form_prompt()
        schema_model = PhotoFormSchema
    elif mode == "Health_Form":
        prompt_text = get_health_form_prompt()
        schema_model = HealthFormSchema
    else:
        prompt_text = get_general_prompt()
        schema_model = GeneralExtractionSchema

    # 6. Run the Llama OCR Generation
    inference_start_time = time.time()
    markdown_result : str|Any = run_ocr_inference(engine, image_uri, prompt_text=prompt_text, schema_model=schema_model)
    
    if mode == "General":
        # Unbox the JSON to get the raw markdown
        try:
            parsed_json = json.loads(markdown_result)
            markdown_result = parsed_json.get("markdown_content", markdown_result)
        except json.JSONDecodeError:
            logger.warning("Failed to parse JSON for General mode. Using raw output.")
            
        markdown_result = markdownify.markdownify(markdown_result, heading_style="ATX")
        from src.utils.formatter import repair_markdown_table
        markdown_result = repair_markdown_table(markdown_result)
        
    inference_elapsed = time.time() - inference_start_time
    
    # 7. Stop Tracking and Output Results to Console
    logger.info("="*40)
    logger.info(f"               OCR RESULT ({mode})")
    logger.info("="*40)
    logger.info(f"\n{markdown_result}")
    logger.info("="*40 + "\n")
    
    total_elapsed = time.time() - global_start_time
    monitor.stop_and_report(total_time=total_elapsed, inference_time=inference_elapsed)
    
    # 8. Auto-save the results
    docx_path = export_to_docx(markdown_result, image_path_str, mode=mode)
        
    logger.info("SUCCESS: Result saved to:")
    logger.info(f"      - {docx_path}")

if __name__ == "__main__":
    main()
