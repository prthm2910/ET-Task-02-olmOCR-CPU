import base64
import mimetypes
import logging

logger = logging.getLogger(__name__)

def encode_image(path):
    """
    Reads an image file from disk and converts it to a base64 encoded data URI.
    Automatically detects the correct MIME type (e.g., image/jpeg or image/png).
    """
    mime_type, _ = mimetypes.guess_type(path)
    if not mime_type:
        mime_type = "image/jpeg" # Fallback if unknown
        
    logger.debug(f"      Identified MIME type: {mime_type}")
        
    with open(path, "rb") as f:
        b64_data = base64.b64encode(f.read()).decode("utf-8")
        return f"data:{mime_type};base64,{b64_data}"
