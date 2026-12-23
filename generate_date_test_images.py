# generate_date_test_images.py
import os
from PIL import Image, ImageDraw, ImageFont

SCREENSHOTS_DIR = "screenshots"
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

date_test_cases = [
    {
        "file_name": "test_dt_1_ocr_format.png",
        "title": "Receipt with Standard Date",
        "vehicle": "LEB-15-9988",
        "token": "9812345671",
        "amount": "1000",
        "cnic": "35202-1234567-1",
        "date_text": "Date & Time: 15-Oct-2026 04:15 PM",  # Explicit Text Date
        "desc": "Testing OCR extraction from Text (Format 1)"
    },
    {
        "file_name": "test_dt_2_numeric_format.png",
        "title": "Receipt with YYYY-MM-DD Date",
        "vehicle": "RLP-2044",
        "token": "5544332211",
        "amount": "2500",
        "cnic": "42101-5544332-9",
        "date_text": "Transaction Date: 2026-10-12 18:45:00",  # YYYY-MM-DD format
        "desc": "Testing OCR extraction from Text (Format 2)"
    },
    {
        "file_name": "test_dt_3_no_date_text.png",
        "title": "Receipt WITHOUT Date Text",
        "vehicle": "ICT-8890 A",
        "token": "4451238910",
        "amount": "1500",
        "cnic": "37405-9988776-3",
        "date_text": None,  # NO DATE IN OCR TEXT!
        "desc": "Testing File Creation Timestamp Fallback"
    },
    {
        "file_name": "test_dt_4_slash_format.png",
        "title": "Receipt with Slash Date",
        "vehicle": "APL-5678",
        "token": "1029384756",
        "amount": "3000",
        "cnic": "38403-1122334-5",
        "date_text": "Date: 05/10/2026 09:15",  # Slash format date
        "desc": "Testing OCR extraction from Text (Format 3)"
    }
]

def create_date_test_screenshot(data):
    img_width, img_height = 400, 650
    image = Image.new("RGB", (img_width, img_height), color="#FFFFFF")
    draw = ImageDraw.Draw(image)

    # Top Header Bar
    draw.rectangle([(0, 0), (img_width, 70)], fill="#1E293B")
    
    try:
        font_bold = ImageFont.truetype("DejaVuSans-Bold.ttf", 15)
        font_medium = ImageFont.truetype("DejaVuSans.ttf", 13)
        font_small = ImageFont.truetype("DejaVuSans.ttf", 11)
    except:
        font_bold = font_medium = font_small = ImageFont.load_default()

    draw.text((20, 20), data["title"], fill="#FFFFFF", font=font_bold)
    draw.text((20, 45), f"Test: {data['desc']}", fill="#0284C7", font=font_small)

    # Card Body
    draw.rectangle([(20, 90), (img_width - 20, 600)], outline="#CBD5E1", width=2)

    y_offset = 120
    fields = [
        ("CNIC Number:", data["cnic"]),
        ("Vehicle No:", data["vehicle"]),
        ("Token Number:", data["token"]),
        ("Amount:", f"Rs. {data['amount']}")
    ]

    # Add Date Field only if explicitly provided in test case
    if data["date_text"]:
        fields.append(("Receipt Date & Time:", data["date_text"]))

    for label, val in fields:
        draw.text((40, y_offset), label, fill="#64748B", font=font_small)
        y_offset += 20
        draw.text((40, y_offset), val, fill="#0F172A", font=font_bold)
        y_offset += 35
        draw.line([(40, y_offset), (img_width - 40, y_offset)], fill="#E2E8F0", width=1)
        y_offset += 15

    file_path = os.path.join(SCREENSHOTS_DIR, data["file_name"])
    image.save(file_path)
    print(f"📸 Generated: {data['file_name']} -> [{data['desc']}]")

if __name__ == "__main__":
    print("Generating Date & Time Extraction Test Images...\n")
    for sample in date_test_cases:
        create_date_test_screenshot(sample)
    print(f"\n✅ All 4 Date Test Images created inside '{SCREENSHOTS_DIR}/' folder!")