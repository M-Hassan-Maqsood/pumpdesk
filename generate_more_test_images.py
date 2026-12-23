# generate_more_test_images.py
import os
from PIL import Image, ImageDraw, ImageFont

SCREENSHOTS_DIR = "screenshots"
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

# 10 New Advanced Test Cases with Edge-case Variations
additional_test_cases = [
    {
        "file_name": "test_sample_10_suffix_A.png",
        "title": "Government Petrol Subsidy / حکومت پنجاب",
        "header_code": "PMP-101",
        "vehicle": "LEB-12-5678 A",   # Vehicle Plate ending with letter 'A'
        "token": "9812345670",       # 10-digit token
        "amount": "1000",
        "cnic": "3520212345678",     # 13 Digits WITHOUT hyphens
        "status": "APPROVED / منظور"
    },
    {
        "file_name": "test_sample_11_suffix_B.png",
        "title": "Subsidy Portal / حکومت سندھ",
        "header_code": "SND-002",
        "vehicle": "KHI 19 4321 B",   # Spaced plate with letter 'B'
        "token": "Ref: 54321",        # Short 5-digit token with label
        "amount": "2500",
        "cnic": "42201-9876543-2",
        "status": "VERIFIED / تصدیق شدہ"
    },
    {
        "file_name": "test_sample_12_kpk_new.png",
        "title": "E-Fuel Pass / حکومت خیبر پختونخوا",
        "header_code": "KPK-909",
        "vehicle": "PES-8877",        # New 3-letter plate format
        "token": "1029384756",
        "amount": "1500",
        "cnic": "17301-4433221-7",
        "status": "APPROVED / منظور"
    },
    {
        "file_name": "test_sample_13_balochistan.png",
        "title": "Fuel Subsidy Scheme / حکومت بلوچستان",
        "header_code": "BAL-303",
        "vehicle": "QTA-14-1122",     # Quetta Old Format
        "token": "887766",            # 6-digit token
        "amount": "3000",
        "cnic": "5440099887761",      # 13-digit no-hyphen CNIC
        "status": "SUCCESSFUL / منظور"
    },
    {
        "file_name": "test_sample_14_islamabad.png",
        "title": "Federal Subsidy App / حکومت پاکستان",
        "header_code": "ICT-555",
        "vehicle": "ICT-20-9988 C",   # ICT plate with Suffix 'C'
        "token": "ID: 6543210987",
        "amount": "4000",
        "cnic": "37405-1122334-9",
        "status": "VERIFIED / تصدیق شدہ"
    },
    {
        "file_name": "test_sample_15_no_space_plate.png",
        "title": "Subsidy Verification / حکومت پنجاب",
        "header_code": "LHR-012",
        "vehicle": "MN182965A",       # Multan plate without spaces/hyphens with Suffix 'A'
        "token": "7788990011",
        "amount": "500",
        "cnic": "36302-8877665-4",
        "status": "APPROVED / منظور"
    },
    {
        "file_name": "test_sample_16_rawalpindi.png",
        "title": "Government Relief Scheme / حکومت پنجاب",
        "header_code": "RWP-808",
        "vehicle": "RLP-22-1001",     # Rawalpindi old plate
        "token": "4433221100",
        "amount": "2000",
        "cnic": "3740512345678",      # No hyphen CNIC
        "status": "SUCCESSFUL / منظور"
    },
    {
        "file_name": "test_sample_17_gujranwala.png",
        "title": "Petrol Subsidy Pass / حکومت پنجاب",
        "header_code": "GRW-404",
        "vehicle": "GWA-1234",        # Gujranwala new plate
        "token": "123456",            # 6-digit token
        "amount": "1500",
        "cnic": "34101-6655443-1",
        "status": "VERIFIED / تصدیق شدہ"
    },
    {
        "file_name": "test_sample_18_faisalabad.png",
        "title": "E-Subsidy Portal / حکومت پنجاب",
        "header_code": "FSD-707",
        "vehicle": "FD-15-8899 B",    # Faisalabad 2-letter + year + suffix
        "token": "9988776655",
        "amount": "3500",
        "cnic": "33100-3322110-5",
        "status": "APPROVED / منظور"
    },
    {
        "file_name": "test_sample_19_sarkari.png",
        "title": "Government Subsidy Receipt / حکومت پنجاب",
        "header_code": "SYS-001",
        "vehicle": "SGA-101",         # Government official plate style
        "token": "5566778899",
        "amount": "5000",
        "cnic": "35201-9900112-3",
        "status": "APPROVED / منظور"
    }
]

def create_mock_screenshot(data):
    img_width, img_height = 400, 750
    image = Image.new("RGB", (img_width, img_height), color="#F4F6F9")
    draw = ImageDraw.Draw(image)

    # 1. Top Bar
    draw.rectangle([(0, 0), (img_width, 80)], fill="#0B6623")
    
    try:
        font_large = ImageFont.truetype("DejaVuSans-Bold.ttf", 16)
        font_medium = ImageFont.truetype("DejaVuSans.ttf", 14)
        font_small = ImageFont.truetype("DejaVuSans.ttf", 12)
    except:
        font_large = font_medium = font_small = ImageFont.load_default()

    draw.text((20, 15), "Govt Subsidy App / حکومت", fill="white", font=font_large)
    draw.text((20, 45), f"Terminal ID: {data['header_code']}", fill="#A3E635", font=font_small)

    # 2. Card Container
    card_box = [(20, 100), (img_width - 20, 680)]
    draw.rectangle(card_box, fill="white", outline="#D0D5DD", width=2)

    # Status Badge
    draw.rectangle([(40, 120), (img_width - 40, 160)], fill="#E8F5E9")
    draw.text((50, 132), f"STATUS: {data['status']}", fill="#2E7D32", font=font_large)

    # 3. Content Fields
    y_offset = 180
    
    fields = [
        ("CNIC Number / شناختی کارڈ:", data["cnic"]),
        ("Vehicle No / گاڑی کا نمبر:", data["vehicle"]),
        ("Token Number / ٹوکن نمبر:", data["token"]),
        ("Subsidy Amount / رقم:", f"Rs. {data['amount']}"),
        ("Date & Time / تاریخ:", "15-Oct-2026 04:15 PM")
    ]

    for label, value in fields:
        draw.text((40, y_offset), label, fill="#667085", font=font_small)
        y_offset += 20
        draw.text((40, y_offset), value, fill="#101828", font=font_large)
        y_offset += 35
        draw.line([(40, y_offset), (img_width - 40, y_offset)], fill="#EAECF0", width=1)
        y_offset += 15

    draw.text((50, 695), "Official Receipt - Do Not Share", fill="#98A2B3", font=font_small)

    file_path = os.path.join(SCREENSHOTS_DIR, data["file_name"])
    image.save(file_path)
    print(f"📸 Created new test image: {data['file_name']} -> [{data['vehicle']} | {data['cnic']}]")

if __name__ == "__main__":
    print("Generating 10 new test images with advanced edge cases...\n")
    for sample in additional_test_cases:
        create_mock_screenshot(sample)
    print(f"\n✅ All 10 additional test images created inside '{SCREENSHOTS_DIR}/' folder!")