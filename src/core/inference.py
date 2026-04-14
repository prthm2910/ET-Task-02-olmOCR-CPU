import logging
from typing import Union
from src.core.engine import OCREngine
from src.core.nvidia_engine import NvidiaEngine
from src.utils.prompts import get_photo_form_prompt

logger = logging.getLogger(__name__)

MODEL_SPECIFIC_INSTRUCTIONS = {
    "meta/llama-3.2-90b-vision-instruct": "\n\n### CRITICAL: Output ONLY plain [TAGS]. DO NOT USE **BOLD** OR MARKDOWN. Start directly with [TITLE]."
}

def run_ocr_inference(engine: Union[OCREngine, NvidiaEngine], image_uri: str, prompt_text: str = None):
    """
    Constructs the highly-specific chat payload and sends it 
    to the underlying generator (Local GGUF or NVIDIA API).
    """
    if prompt_text is None:
        prompt_text = get_photo_form_prompt()

    logger.info("[4/4] Starting OCR inference (Generating text from image)...")
    
    if isinstance(engine, NvidiaEngine):
        model_name = getattr(engine, "model_name", None)
        if model_name in MODEL_SPECIFIC_INSTRUCTIONS:
            prompt_text += MODEL_SPECIFIC_INSTRUCTIONS[model_name]
            
        # For NVIDIA API, separating instructions into a system message often prevents 'echoing'
        messages = [
            {
                "role": "system",
                "content": "You are a highly accurate OCR system. Your task is to extract data from images into a specific tagged format. Output ONLY the tags. No conversational text."
            },
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": f"Convert this image into the following structure:\n{prompt_text}"},
                    {"type": "image_url", "image_url": {"url": image_uri}}
                ]
            }
        ]
    else:
        # Local engine (llama-cpp-python) logic
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt_text},
                    {"type": "image_url", "image_url": {"url": image_uri}}
                ]
            }
        ]

    response = engine.create_chat_completion(messages=messages)
    
    # Drill down into OpenAI dict format
    return response["choices"][0]["message"]["content"]
