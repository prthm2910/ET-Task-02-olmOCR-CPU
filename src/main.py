import sys
import os
import time
from pathlib import Path

import markdownify
import json

# Need to ensure the root directory is in the path to import src modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.engine import OCREngine
from src.core.inference import run_ocr_inference
from src.utils.image import encode_image
from src.utils.tracking import ResourceMonitor
from src.utils.exporter import export_to_docx
from src.utils.prompts import get_photo_form_prompt, get_health_form_prompt, get_general_prompt
from src.utils.formatter import repair_markdown_table

def main():
    """
    Main orchestration function for running local olmOCR inference.
    """
    default_image_path_str = r"data/input/Photo_Form/Photo_Form_001.png"
    default_mode = "Photo_Form"

    print(f"--- Starting olmOCR Script (CPU default_mode) ---")
    print(f"default_mode: {default_mode}\n")
    
    # 1. Validate Input
    image_path = Path(default_image_path_str)
    if not image_path.exists():
        print(f"ERROR: Could not find image at '{default_image_path_str}'. Exiting.")
        sys.exit(1)
        
    global_start_time = time.time()
    
    # 2. Start Background Tracking
    monitor = ResourceMonitor()
    monitor.start()
    
    # 3. Initialize the Engine
    engine = OCREngine(default_models_dir="default_models")
    
    # 4. Prepare the Image
    print(f"[3/4] Encoding target image: '{default_image_path_str}'...")
    image_uri = encode_image(default_image_path_str)
    
    # 5. Determine Prompt
    if default_mode == "Photo_Form":
        prompt_text = get_photo_form_prompt()
    elif default_mode == "Health_Form":
        prompt_text = get_health_form_prompt()
    else:
        prompt_text = get_general_prompt()

    # 6. Run the Llama OCR Generation
    inference_start_time = time.time()
    markdown_result = run_ocr_inference(engine, image_uri, prompt_text=prompt_text)
    if default_mode == "General":
        markdown_result = markdownify.markdownify(markdown_result, heading_style="ATX")
        markdown_result = repair_markdown_table(markdown_result)
    inference_elapsed = time.time() - inference_start_time
    
    # 7. Stop Tracking and Output Results to Console
    print("="*40)
    print(f"               OCR RESULT ({default_mode})")
    print("="*40)
    print(markdown_result)
    print("="*40 + "\n\n")
    
    total_elapsed = time.time() - global_start_time
    monitor.stop_and_report(total_time=total_elapsed, inference_time=inference_elapsed)
    
    # 8. Auto-save the results
    docx_path = export_to_docx(markdown_result, default_image_path_str, mode=default_mode)
        
    print(f"SUCCESS: Result saved to:")
    print(f"      - {docx_path}")

if __name__ == "__main__":
    main()
