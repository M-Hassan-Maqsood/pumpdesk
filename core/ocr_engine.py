# core/ocr_engine.py
import cv2
import pytesseract

def extract_text_from_image(image_path):
    """Image se pytesseract ke zariye text read karta hai"""
    try:
        img = cv2.imread(image_path)
        if img is None:
            return ""
        
        # Pre-processing: Grayscale scale to improve OCR accuracy
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Pytesseract text extraction
        text = pytesseract.image_to_string(gray)
        return text
    except Exception as e:
        print(f"OCR Error on {image_path}: {e}")
        return ""