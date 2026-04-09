import json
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
    
    schema_str = ""
    if schema_model:
        schema_str = f"\n\nREQUIRED JSON STRUCTURE TO FOLLOW:\n{json.dumps(schema_model.model_json_schema(), indent=2)}"

    if isinstance(engine, NvidiaEngine):
        messages = [
            {
                "role": "system",
                "content": "You are a specialized JSON data extractor. CRITICAL REQUIREMENT: You must output ONLY raw JSON. You must NOT wrap your output in ```json or ``` markdown blocks. You must NOT output any conversational text.\n\nIMPORTANT KEY RULE: Your JSON properties MUST exactly match the keys defined in the schema. Do NOT aggregate fields. Do NOT use the 'description' text as the JSON key!\n\nVISUAL RULE: If a word, line, or entire sentence has a line drawn through it (strikethrough/crossed out), you MUST completely omit it. Only transcribe the clean, corrected text. NEVER concatenate crossed-out text with the corrected text!"
            },
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": f"{prompt_text}{schema_str}\n\nIMPORTANT: Start your response EXACTLY with {{ and end EXACTLY with }}. Do NOT wrap the JSON in ```json blocks or include conversational preamble. ANY other format is a failure."},
                    {"type": "image_url", "image_url": {"url": image_uri}}
                ]
            }
        ]
    else:
        # Local engine (llama-cpp-python) logic
        messages = [
            {
                "role": "system",
                "content": "You are a specialized JSON data extractor. Output strictly in valid JSON format according to the supplied schema with no preambles. Do NOT use markdown code blocks like ```json. Your JSON keys MUST exactly match the defined schema properties. Do NOT aggregate or use descriptions as keys.\n\nVISUAL RULE: If a word, line, or entire sentence has a line drawn through it (strikethrough/crossed out), you MUST completely omit it. Only transcribe the clean, corrected text. NEVER concatenate crossed-out text with the corrected text!"
            },
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": f"{prompt_text}{schema_str}\n\nIMPORTANT: Start your response EXACTLY with {{ and end EXACTLY with }}. ANY other format is a failure."},
                    {"type": "image_url", "image_url": {"url": image_uri}}
                ]
            }
        ]

    response = engine.create_chat_completion(messages=messages, response_format=response_format)
    
    # Drill down into OpenAI dict format
    return response["choices"][0]["message"]["content"]
