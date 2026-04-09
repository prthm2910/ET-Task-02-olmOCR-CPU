from typing import Union, Type
from pydantic import BaseModel
from src.core.engine import OCREngine
from src.core.nvidia_engine import NvidiaEngine

def run_ocr_inference(engine: Union[OCREngine, NvidiaEngine], image_uri: str, prompt_text: str, schema_model: Type[BaseModel] = None):
    """
    Constructs the structured chat payload and sends it 
    to the underlying generator (Local GGUF or NVIDIA API).
    """

    print("[4/4] Starting OCR inference (Generating structured JSON from image)...")
    
    response_format = None
    if schema_model:
        response_format = {
            "type": "json_schema",
            "json_schema": {
                "name": schema_model.__name__,
                "schema": schema_model.model_json_schema(),
                "strict": True
            }
        }
    
    if isinstance(engine, NvidiaEngine):
        messages = [
            {
                "role": "system",
                "content": "You are a highly accurate OCR system. Your task is to extract data from images strictly matching the provided JSON schema."
            },
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt_text},
                    {"type": "image_url", "image_url": {"url": image_uri}}
                ]
            }
        ]
    else:
        # Local engine (llama-cpp-python) logic
        messages = [
            {
                "role": "system",
                "content": "You are a highly accurate OCR system. Output strictly in valid JSON format according to the supplied schema."
            },
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt_text},
                    {"type": "image_url", "image_url": {"url": image_uri}}
                ]
            }
        ]

    response = engine.create_chat_completion(messages=messages, response_format=response_format)
    
    # Drill down into OpenAI dict format
    return response["choices"][0]["message"]["content"]
