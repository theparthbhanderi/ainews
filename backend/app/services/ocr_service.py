import logging
import re
import easyocr
import os

logger = logging.getLogger(__name__)

# Initialize EasyOCR reader (this will download model files on first run if not present)
# Using ['en'] for English, can add more languages if needed
try:
    reader = easyocr.Reader(['en'], gpu=False) # Setting gpu=False for better compatibility unless user has GPUs
    logger.info("✅ EasyOCR Reader initialized successfully")
except Exception as e:
    logger.error(f"❌ Failed to initialize EasyOCR Reader: {str(e)}")
    reader = None

def clean_ocr_text(text: str) -> str:
    """Clean the text extracted by OCR."""
    if not text:
        return ""
    text = re.sub(r'\n+', ' ', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def extract_text_from_image(image_path: str) -> str:
    """
    Extract text from an uploaded image using local EasyOCR.
    """
    try:
        if reader is None:
            raise RuntimeError("EasyOCR reader is not initialized")

        logger.info(f"🖼️ Running local OCR (EasyOCR) on: {image_path}")
        
        # Read the image
        results = reader.readtext(image_path)
        
        # results is a list of tuples: (bbox, text, confidence)
        extracted_texts = [res[1] for res in results]
        full_text = " ".join(extracted_texts)
        
        cleaned = clean_ocr_text(full_text)
        logger.info(f"✅ Local OCR Extracted: {len(cleaned)} chars")
        return cleaned

    except Exception as e:
        logger.error(f"❌ Local OCR extraction failed: {str(e)}")
        raise e
