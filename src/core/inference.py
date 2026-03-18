from src.core.engine import OlmOCREngine
from src.utils.prompts import get_prompt

def run_ocr_inference(engine: OlmOCREngine, image_uri: str, prompt_text: str = None):
    """
    Constructs the olmOCR highly-specific chat payload and sends it 
    to the underlying llama.cpp generator.
    """
    if prompt_text is None:
        prompt_text = get_prompt()
        
    print("[4/4] Starting OCR inference (Generating text from image)...")
    
    response = engine.create_chat_completion(
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt_text},
                    {"type": "image_url", "image_url": {"url": image_uri}}
                ]
            }
        ]
    )
    
    # Drill down into OpenAI dict format
    return response["choices"][0]["message"]["content"]
