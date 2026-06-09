import base64
import io
import logging

from PIL import Image

logger = logging.getLogger(__name__)

def encode_image(path):
    """
    Reads an image file from disk and converts it to a base64 encoded data URI.
    Converts to JPEG to reduce payload size and memory overhead.
    """
    with Image.open(path) as img:
        img_rgb = img.convert("RGB")
        buf = io.BytesIO()
        img_rgb.save(buf, format="JPEG", quality=85)
        b64_data = base64.b64encode(buf.getvalue()).decode("utf-8")
        return f"data:image/jpeg;base64,{b64_data}"