import os
import base64
from llama_cpp import Llama
from llama_cpp.llama_chat_format import Qwen25VLChatHandler

# Set parameters
MODEL_PATH = r"models\allenai_olmOCR-2-7B-1025-Q4_K_M.gguf"
# Pointing to the WRONG file type to force a Python Crash as requested
WRONG_MMPROJ_PATH = MODEL_PATH 

def encode_image(image_path):
    """Encodes a local image to base64 for llama-cpp-python"""
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

def test_missing_mmproj_crash_with_local_image():
    print("--- [SCENARIO]: Handling LOCAL IMAGES without mmproj weights ---")
    
    # Path to an image you want to test (e.g. your_doc.png)
    local_image_path = "test_image.png"
    
    # 1. Check if local image exists for the test
    if os.path.exists(local_image_path):
        print(f"Loading local image: {local_image_path}...")
        base64_str = encode_image(local_image_path)
        image_url = f"data:image/png;base64,{base64_str}"
    else:
        print(f"(No local image found at {local_image_path}, using a fake URL for trigger)")
        image_url = "https://example.com/mock.jpg"

    # 2. This will CRASH because WRONG_MMPROJ_PATH points to the LLM, not the Vision Projector
    print(f"Initializing Vision Handler with: {WRONG_MMPROJ_PATH}...")
    
    chat_handler = Qwen25VLChatHandler(clip_model_path=WRONG_MMPROJ_PATH)

    llm = Llama(
        model_path=MODEL_PATH,
        chat_handler=chat_handler,
        n_ctx=2048,
        verbose=False
    )
    
    messages = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "Extract text from this local file."},
                {"type": "image_url", "image_url": {"url": image_url}}
            ]
        }
    ]
    
    llm.create_chat_completion(messages=messages)

if __name__ == "__main__":
    test_missing_mmproj_crash_with_local_image()
