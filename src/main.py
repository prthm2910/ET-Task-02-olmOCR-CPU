import sys
import os
import time
from pathlib import Path

# Need to ensure the root directory is in the path to import src modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.engine import OlmOCREngine
from src.core.inference import run_ocr_inference
from src.utils.image import encode_image
from src.utils.tracking import ResourceMonitor

def main(image_path_str: str):
    """
    Main orchestration function for running local olmOCR inference 
    and automatically saving the Markdown output to data/output.
    """
    print("--- Starting olmOCR Script ---\n")
    
    # 1. Validate Input
    image_path = Path(image_path_str)
    if not image_path.exists():
        print(f"ERROR: Could not find image at '{image_path_str}'. Exiting.")
        sys.exit(1)
        
    global_start_time = time.time()
    
    # 2. Start Background Tracking
    monitor = ResourceMonitor()
    monitor.start()
    
    # 3. Initialize the Engine
    # This automatically downloads/loads the 6GB required GGUF weights
    engine = OlmOCREngine(models_dir="models")
    
    # 4. Prepare the Image
    print(f"[3/4] Encoding target image: '{image_path_str}'...")
    image_uri = encode_image(image_path_str)
    print("      Image successfully encoded to base64 data URI.\n")
    
    # 5. Run the Llama OCR Generation
    inference_start_time = time.time()
    markdown_result = run_ocr_inference(engine, image_uri)
    inference_elapsed = time.time() - inference_start_time
    
    # 6. Stop Tracking and Output Results to Console
    print("="*40)
    print("               OCR RESULT")
    print("="*40)
    print(markdown_result)
    print("="*40 + "\n\n\n\n\n")
    
    total_elapsed = time.time() - global_start_time
    monitor.stop_and_report(total_time=total_elapsed, inference_time=inference_elapsed)
    
    # 7. Auto-save the results to file
    base_name = image_path.stem
    output_filename = f"{base_name}-Output.txt"
    output_path = Path("data/output") / output_filename
    
    # Ensure the output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(markdown_result)
        
    print(f"SUCCESS: Result saved to {output_path}")

if __name__ == "__main__":
    # If a file is passed as an argument use that, otherwise default to the showcase layout handling
    if len(sys.argv) > 1:
        target_file = sys.argv[1]
    else:
        # Default test image provided by user
        target_file = "ENTER_YOUR_IMAGE_PATH_HERE"
        
    main(target_file)
