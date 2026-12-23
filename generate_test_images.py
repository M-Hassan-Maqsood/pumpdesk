# generate_test_images.py
import os
from PIL import Image, ImageDraw, ImageFont

# Ensure screenshots directory exists
SCREENSHOTS_DIR = "screenshots"
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

# Extended Test Cases covering all Pakistani edge cases
test_cases = [
    {
        "file_name": "test_sample_1_old_bike.png",
        "title": "Government Petrol Subsidy / حکومت پنجاب",
        "header_code": "WF 536",  # Static code to test noise bypass
        "vehicle": "LEB-14-4523",  # Old format with Model Year
        "token": "9845123221",     # 10-Digit Token
        "amount": "500",
        "cnic": "35202-9876543-1", # CNIC with Hyphens
        "status": "APPROVED / منظور"
    },
    {
        "file_name": "test_sample_2_new_plate.png",
        "title": "Government Relief Portal / حکومت پاکستان",
        "header_code": "POS-102",
        "vehicle": "APL-1234",     # New format without Model Year
        "token": "Token: 1029384756",
        "amount": "3500",
        "cnic": "3840311223345",   # CNIC WITHOUT Hyphens (13 Digits)
        "status": "SUCCESSFUL / منظور"
    },
    {
        "file_name": "test_sample_3_no_hyphen_plate.png",
        "title": "Subsidy Verification / حکومت سندھ",
        "header_code": "PK-2026",
        "vehicle": "ICT8890",      # Plate WITHOUT Hyphen/Space
        "token": "4451238910",
        "amount": "1000",
        "cnic": "42101-5544332-9",
        "status": "VERIFIED / تصدیق شدہ"
    },
    {
        "file_name": "test_sample_4_3letter_old.png",
        "title": "E-Subsidy Pass / حکومت خیبر پختونخوا",
        "header_code": "SYS-99",
        "vehicle": "ABC-12-2965",  # 3-Letter + Model Year
        "token": "8876123409",
        "amount": "2000",
        "cnic": "3120287654321",   # CNIC WITHOUT Hyphens
        "status": "APPROVED / منظور"
    },
    {
        "file_name": "test_sample_5_short_new.png",
        "title": "Fuel Subsidy Scheme / حکومت بلوچستان",
        "header_code": "WF536",
        "vehicle": "RLP-204",      # New format with 3 Digits
        "token": "7761209384",
        "amount": "5000",
        "cnic": "33100-1234567-8",
        "status": "SUCCESSFUL / منظور"
    },
    {
        "file_name": "test_sample_6_spaced_plate.png",
        "title": "Subsidy Receipt / حکومت پنجاب",
        "header_code": "REG-01",
        "vehicle": "LEA 18 9081",   # Spaced Old Plate Format
        "token": "9544332211",
        "amount": "1500",
        "cnic": "37405-9988776-3",
        "status": "VERIFIED / تصدیق شدہ"
    },
    {
        "file_name": "test_sample_7_spaced_plate.png",
        "title": "Subsidy Receipt / حکومت پنجاب",
        "header_code": "REG-04",
        "vehicle": "LEA-18-9081A",   # Spaced Old Plate Format
        "token": "6544335211",
        "amount": "1500",
        "cnic": "37405-9988776-3",
        "status": "VERIFIED / تصدیق شدہ"
    },
    {
        "file_name": "test_sample_8_spaced_plate.png",
        "title": "Subsidy Receipt / حکومت پنجاب",
        "header_code": "REG-03",
        "vehicle": "LEA189081A",   # Spaced Old Plate Format
        "token": "5244332291",
        "amount": "1500",
        "cnic": "37405-9988776-3",
        "status": "VERIFIED / تصدیق شدہ"
    },
    {
        "file_name": "test_sample_9_spaced_plate.png",
        "title": "Subsidy Receipt / حکومت پنجاب",
        "header_code": "REG-02",
        "vehicle": "LEA189081",   # Spaced Old Plate Format
        "token": "5544332219",
        "amount": "1500",
        "cnic": "37405-9988776-3",
        "status": "VERIFIED / تصدیق شدہ"
    }
]

def create_mock_screenshot(data):
    # Mobile screen canvas dimensions (400x750 px)
    img_width, img_height = 400, 750
    image = Image.new("RGB", (img_width, img_height), color="#F4F6F9")
    draw = ImageDraw.Draw(image)

    # 1. Top Bar with Header Noise
    draw.rectangle([(0, 0), (img_width, 80)], fill="#0B6623")  # Green Header
    
    try:
        font_large = ImageFont.truetype("DejaVuSans-Bold.ttf", 16)
        font_medium = ImageFont.truetype("DejaVuSans.ttf", 14)
        font_small = ImageFont.truetype("DejaVuSans.ttf", 12)
    except:
        font_large = font_medium = font_small = ImageFont.load_default()

    # App Title & Header Noise Code
    draw.text((20, 15), "Govt Subsidy App / حکومت", fill="white", font=font_large)
    draw.text((20, 45), f"Terminal ID: {data['header_code']}", fill="#A3E635", font=font_small)

    # 2. Card Container
    card_box = [(20, 100), (img_width - 20, 680)]
    draw.rectangle(card_box, fill="white", outline="#D0D5DD", width=2)

    # Success Status Badge
    draw.rectangle([(40, 120), (img_width - 40, 160)], fill="#E8F5E9")
    draw.text((50, 132), f"STATUS: {data['status']}", fill="#2E7D32", font=font_large)

    # 3. Content Fields
    y_offset = 180
    
    fields = [
        ("CNIC Number / شناختی کارڈ:", data["cnic"]),
        ("Vehicle No / گاڑی کا نمبر:", data["vehicle"]),
        ("Token Number / ٹوکن نمبر:", data["token"]),
        ("Subsidy Amount / رقم:", f"Rs. {data['amount']}"),
        ("Date & Time / تاریخ:", "15-Oct-2026 03:30 PM")
    ]

    for label, value in fields:
        # Label Text
        draw.text((40, y_offset), label, fill="#667085", font=font_small)
        y_offset += 20
        # Value Text
        draw.text((40, y_offset), value, fill="#101828", font=font_large)
        y_offset += 35
        # Line Divider
        draw.line([(40, y_offset), (img_width - 40, y_offset)], fill="#EAECF0", width=1)
        y_offset += 15

    # Footer Notice
    draw.text((50, 695), "Official Receipt - Do Not Share", fill="#98A2B3", font=font_small)

    # Save to screenshots folder
    file_path = os.path.join(SCREENSHOTS_DIR, data["file_name"])
    image.save(file_path)
    print(f"📸 Created test case: {data['file_name']} -> [{data['vehicle']} | {data['cnic']}]")

if __name__ == "__main__":
    print("Generating comprehensive Pakistani OCR test images...\n")
    for sample in test_cases:
        create_mock_screenshot(sample)
    print(f"\n✅ All {len(test_cases)} test images generated inside '{SCREENSHOTS_DIR}/' folder!")