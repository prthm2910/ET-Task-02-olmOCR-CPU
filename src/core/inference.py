from src.core.engine import OlmOCREngine

def run_ocr_inference(engine: OlmOCREngine, image_uri: str):
    """
    Constructs the olmOCR highly-specific chat payload and sends it 
    to the underlying llama.cpp generator.
    """
    print("[4/4] Starting OCR inference (Generating text from image)...")
    
    response = engine.create_chat_completion(
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": (
                        "You are a highly accurate OCR system. Extract all text, handwriting, and structural "
                        "content from the provided document image and output it as standard Markdown.\n"
                        "- Use Markdown layout elements (headers, lists, blockquotes) to match the visual layout.\n"
                        "- Convert all tables into valid Markdown tables.\n"
                        "- Extract mathematical equations into LaTeX format embedded within $ or $$ symbols.\n"
                        "- Maintain the reading order precisely.\n"
                        "- Output ONLY the markdown text, do not include any conversational filler like 'Here is the extracted text'."
                    )},
                    {"type": "image_url", "image_url": {"url": image_uri}}
                ]
            }
        ]
    )
    
    # Drill down into OpenAI dict format
    return response["choices"][0]["message"]["content"]
