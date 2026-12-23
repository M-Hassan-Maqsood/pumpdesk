# core/image_processor.py
import os
from datetime import datetime
from PIL import Image
import pytesseract
from config import SCREENSHOTS_DIR, setup_tesseract
from core.parser import parse_ocr_text
from db.database import save_records_batch, get_processed_filenames

def process_screenshots():
    setup_tesseract()
    if not os.path.exists(SCREENSHOTS_DIR):
        return 0

    existing_files = get_processed_filenames()
    valid_extensions = ('.png', '.jpg', '.jpeg', '.bmp')
    files = [f for f in os.listdir(SCREENSHOTS_DIR) if f.lower().endswith(valid_extensions)]

    records_to_save = []

    for file in files:
        if file in existing_files:
            continue

        file_path = os.path.join(SCREENSHOTS_DIR, file)
        try:
            img = Image.open(file_path)
            ocr_text = pytesseract.image_to_string(img, lang='eng')
            data = parse_ocr_text(ocr_text)

            # Standardized Date & Time
            final_timestamp = data.get('receipt_date')
            if not final_timestamp:
                file_mtime = os.path.getmtime(file_path)
                final_timestamp = datetime.fromtimestamp(file_mtime).strftime('%Y-%m-%d %H:%M:%S')

            records_to_save.append((file, data['cnic'], data['bike_no'], data['amount'], data['token'], data['status'], final_timestamp))
        except Exception as e:
            print(f"Error processing {file}: {e}")

    if records_to_save:
        save_records_batch(records_to_save)

    return len(records_to_save)