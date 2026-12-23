#!/usr/bin/env python3
"""
Generate edge-case receipt screenshots and verify OCR + parser extraction.

Usage:
    python generate_and_test_edge_cases.py           # generate + test
    python generate_and_test_edge_cases.py --generate-only
    python generate_and_test_edge_cases.py --test-only
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime

from PIL import Image, ImageDraw, ImageFont

from core.parser import parse_ocr_text

try:
    import pytesseract
except ImportError:
    pytesseract = None

EDGE_DIR = os.path.join("screenshots", "edge_cases")
os.makedirs(EDGE_DIR, exist_ok=True)

FONT_LATIN = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_LATIN_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_ARABIC = "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf"
if not os.path.exists(FONT_ARABIC):
    FONT_ARABIC = "/usr/share/fonts/truetype/noto/NotoNaskhArabicUI-Regular.ttf"

# ---------------------------------------------------------------------------
# Image OCR edge cases (Latin / Roman-Urdu labels — readable by tesseract eng)
# ---------------------------------------------------------------------------
IMAGE_CASES = [
    {
        "file_name": "edge_01_sawari_no.png",
        "title": "Edge: Sawari No label",
        "desc": "Roman Urdu vehicle label",
        "fields": [
            ("ID Card No:", "35202-1234567-1"),
            ("Sawari No:", "LEA-18-9081"),
            ("Token Number:", "5544332219"),
            ("Amount:", "Rs. 1500"),
            ("Date:", "15-Oct-2026 03:30 PM"),
        ],
        "expect": {
            "cnic": "35202-1234567-1",
            "bike_no": "LEA-18-9081",
            "token": "5544332219",
            "amount": "1500",
            "receipt_date": "2026-10-15 15:30:00",
        },
    },
    {
        "file_name": "edge_02_savare_no.png",
        "title": "Edge: Savare No label",
        "desc": "Savare spelling variant",
        "fields": [
            ("CNIC Number:", "42101-5544332-9"),
            ("Savare No:", "ICT-8890 A"),
            ("Token:", "4451238910"),
            ("Rs.", "1000"),
            ("Date:", "15-Oct-2026 04:15 PM"),
        ],
        "expect": {
            "cnic": "42101-5544332-9",
            "bike_no": "ICT-8890 A",
            "token": "4451238910",
            "amount": "1000",
            "receipt_date": "2026-10-15 16:15:00",
        },
    },
    {
        "file_name": "edge_03_vichel_misspell.png",
        "title": "Edge: Vichel misspelling",
        "desc": "Common plate-label spelling mistake",
        "fields": [
            ("CNIC Number:", "37405-9988776-3"),
            ("Vichel No:", "RLP-22-1001"),
            ("Ref:", "4433221100"),
            ("Amount:", "2000"),
            ("Date:", "2026-10-12 18:45:00"),
        ],
        "expect": {
            "cnic": "37405-9988776-3",
            "bike_no": "RLP-22-1001",
            "token": "4433221100",
            "amount": "2000",
            "receipt_date": "2026-10-12 18:45:00",
        },
    },
    {
        "file_name": "edge_04_compact_plate.png",
        "title": "Edge: Compact plate no separators",
        "desc": "LEA189081A style plate",
        "fields": [
            ("CNIC Number:", "37405-9988776-3"),
            ("Vehicle No:", "LEA189081A"),
            ("Token Number:", "5244332291"),
            ("Subsidy Amount:", "Rs. 1500"),
            ("Date & Time:", "15-Oct-2026 03:30 PM"),
        ],
        "expect": {
            "cnic": "37405-9988776-3",
            "bike_no": "LEA-18-9081 A",
            "token": "5244332291",
            "amount": "1500",
            "receipt_date": "2026-10-15 15:30:00",
        },
    },
    {
        "file_name": "edge_05_no_hyphen_cnic_plate.png",
        "title": "Edge: No-hyphen CNIC + plate",
        "desc": "CNIC digits only + ICT8890",
        "fields": [
            ("ID Card No:", "3840311223345"),
            ("Vehicle No:", "ICT8890"),
            ("Token:", "1029384756"),
            ("Amount:", "Rs. 3500"),
            ("Date:", "15-Oct-2026 03:30 PM"),
        ],
        "expect": {
            "cnic": "38403-1122334-5",
            "bike_no": "ICT-8890",
            "token": "1029384756",
            "amount": "3500",
            "receipt_date": "2026-10-15 15:30:00",
        },
    },
    {
        "file_name": "edge_06_token_overlaps_cnic.png",
        "title": "Edge: Shared digit sequences",
        "desc": "Identity and receipt codes share digits",
        "fields": [
            ("CNIC Number:", "3520212345678"),
            ("Vehicle No:", "LEB-12-5678 A"),
            ("Token Number:", "9812345670"),
            ("Amount:", "Rs. 1000"),
            ("Date:", "15-Oct-2026 04:15 PM"),
        ],
        "expect": {
            "cnic": "35202-1234567-8",
            "bike_no": "LEB-12-5678 A",
            "token": "9812345670",
            "amount": "1000",
            "receipt_date": "2026-10-15 16:15:00",
        },
    },
    {
        "file_name": "edge_07_incomplete_date_oct.png",
        "title": "Edge: Incomplete date 15-Oct 15:20",
        "desc": "Missing year in receipt date",
        "fields": [
            ("CNIC Number:", "35202-9876543-1"),
            ("Sawari No:", "LEB-14-4523"),
            ("Token:", "9845123221"),
            ("Amount:", "Rs. 500"),
            ("Date:", "15-Oct 15:20"),
        ],
        "expect": {
            "cnic": "35202-9876543-1",
            "bike_no": "LEB-14-4523",
            "token": "9845123221",
            "amount": "500",
            "receipt_date": f"{datetime.now().year}-10-15 15:20:00",
        },
    },
    {
        "file_name": "edge_08_incomplete_date_slash.png",
        "title": "Edge: Incomplete slash date",
        "desc": "15/10 09:15 without year",
        "fields": [
            ("ID Card:", "33100-1234567-8"),
            ("Vehicle No:", "RLP-204"),
            ("Token Number:", "7761209384"),
            ("Amount:", "Rs. 5000"),
            ("Date:", "15/10 09:15"),
        ],
        "expect": {
            "cnic": "33100-1234567-8",
            "bike_no": "RLP-204",
            "token": "7761209384",
            "amount": "5000",
            "receipt_date": f"{datetime.now().year}-10-15 09:15:00",
        },
    },
    {
        "file_name": "edge_09_id_colon_token.png",
        "title": "Edge: ID: as token label",
        "desc": "Token labeled as ID:",
        "fields": [
            ("CNIC Number:", "37405-1122334-9"),
            ("Vehicle No:", "ICT-20-9988 C"),
            ("ID:", "6543210987"),
            ("Amount:", "Rs. 4000"),
            ("Date:", "05/10/2026 09:15"),
        ],
        "expect": {
            "cnic": "37405-1122334-9",
            "bike_no": "ICT-20-9988 C",
            "token": "6543210987",
            "amount": "4000",
            "receipt_date": "2026-10-05 09:15:00",
        },
    },
    {
        "file_name": "edge_10_spaced_old_plate.png",
        "title": "Edge: Spaced old plate",
        "desc": "LEA 18 9081 with spaces",
        "fields": [
            ("CNIC Number:", "37405-9988776-3"),
            ("Bike No:", "LEA 18 9081"),
            ("Token Number:", "9544332211"),
            ("Amount:", "Rs. 1500"),
            ("Date:", "15-Oct-2026 03:30 PM"),
        ],
        "expect": {
            "cnic": "37405-9988776-3",
            "bike_no": "LEA-18-9081",
            "token": "9544332211",
            "amount": "1500",
            "receipt_date": "2026-10-15 15:30:00",
        },
    },
    {
        "file_name": "edge_11_short_token_ref.png",
        "title": "Edge: Short five-digit reference",
        "desc": "Five-digit reference code on receipt",
        "fields": [
            ("CNIC Number:", "42201-9876543-2"),
            ("Vehicle No:", "KHI 19 4321 B"),
            ("Ref:", "54321"),
            ("Amount:", "Rs. 2500"),
            ("Date:", "15-Oct-2026 04:15 PM"),
        ],
        "expect": {
            "cnic": "42201-9876543-2",
            "bike_no": "KHI-19-4321 B",
            "token": "54321",
            "amount": "2500",
            "receipt_date": "2026-10-15 16:15:00",
        },
    },
    {
        "file_name": "edge_12_no_date_fallback.png",
        "title": "Edge: No date text",
        "desc": "Parser receipt_date should be None",
        "fields": [
            ("CNIC Number:", "34101-6655443-1"),
            ("Savare No:", "GWA-1234"),
            ("Token:", "123456"),
            ("Amount:", "Rs. 1500"),
        ],
        "expect": {
            "cnic": "34101-6655443-1",
            "bike_no": "GWA-1234",
            "token": "123456",
            "amount": "1500",
            "receipt_date": None,
        },
    },
    {
        "file_name": "edge_13_multan_compact_suffix.png",
        "title": "Edge: Multan compact + suffix",
        "desc": "MN182965A",
        "fields": [
            ("CNIC Number:", "36302-8877665-4"),
            ("Vehicle No:", "MN182965A"),
            ("Token Number:", "7788990011"),
            ("Amount:", "Rs. 500"),
            ("Date:", "15-Oct-2026 04:15 PM"),
        ],
        "expect": {
            "cnic": "36302-8877665-4",
            "bike_no": "MN-18-2965 A",
            "token": "7788990011",
            "amount": "500",
            "receipt_date": "2026-10-15 16:15:00",
        },
    },
    {
        "file_name": "edge_14_saware_and_incomplete_dash.png",
        "title": "Edge: Saware + 15-10 15:20",
        "desc": "Saware label and numeric incomplete date",
        "fields": [
            ("CNIC:", "54400-9988776-1"),
            ("Saware No:", "QTA-14-1122"),
            ("Token:", "887766"),
            ("Amount:", "Rs. 3000"),
            ("Date:", "15-10 15:20"),
        ],
        "expect": {
            "cnic": "54400-9988776-1",
            "bike_no": "QTA-14-1122",
            "token": "887766",
            "amount": "3000",
            "receipt_date": f"{datetime.now().year}-10-15 15:20:00",
        },
    },
]

# ---------------------------------------------------------------------------
# Text-only cases (Urdu Unicode labels — parser logic, no OCR dependency)
# ---------------------------------------------------------------------------
TEXT_CASES = [
    {
        "name": "urdu_sawari_cnic_token",
        "ocr_text": """شناختی کارڈ نمبر
35202-1234567-1
سواری نمبر
LEA-18-9081
ٹوکن نمبر
9812345671
رقم
1000
15-Oct 15:20""",
        "expect": {
            "cnic": "35202-1234567-1",
            "bike_no": "LEA-18-9081",
            "token": "9812345671",
            "amount": "1000",
            "receipt_date": f"{datetime.now().year}-10-15 15:20:00",
        },
    },
    {
        "name": "urdu_id_card_gari",
        "ocr_text": """آئی ڈی کارڈ: 37405-9988776-3
گاڑی کا نمبر: ICT-8890 A
ٹوکن: 4451238910
رقم: 1500
Date: 15/10 09:15""",
        "expect": {
            "cnic": "37405-9988776-3",
            "bike_no": "ICT-8890 A",
            "token": "4451238910",
            "amount": "1500",
            "receipt_date": f"{datetime.now().year}-10-15 09:15:00",
        },
    },
    {
        "name": "mixed_idcard_savari",
        "ocr_text": """ID Card No: 42101-5544332-9
Savari No: APL-1234
Token: 1029384756
Amount: 3500
15-Oct-2026 04:15 PM""",
        "expect": {
            "cnic": "42101-5544332-9",
            "bike_no": "APL-1234",
            "token": "1029384756",
            "amount": "3500",
            "receipt_date": "2026-10-15 16:15:00",
        },
    },
]


def _load_fonts():
    try:
        return (
            ImageFont.truetype(FONT_LATIN_BOLD, 15),
            ImageFont.truetype(FONT_LATIN, 13),
            ImageFont.truetype(FONT_LATIN, 11),
        )
    except OSError:
        default = ImageFont.load_default()
        return default, default, default


def create_edge_image(case: dict) -> str:
    img_width, img_height = 420, 680
    image = Image.new("RGB", (img_width, img_height), color="#FFFFFF")
    draw = ImageDraw.Draw(image)
    font_bold, font_medium, font_small = _load_fonts()

    draw.rectangle([(0, 0), (img_width, 70)], fill="#0F766E")
    draw.text((20, 16), case["title"], fill="#FFFFFF", font=font_bold)
    draw.text((20, 42), case["desc"], fill="#99F6E4", font=font_small)
    draw.rectangle([(20, 90), (img_width - 20, 640)], outline="#CBD5E1", width=2)

    y = 115
    for label, value in case["fields"]:
        draw.text((40, y), label, fill="#64748B", font=font_small)
        y += 22
        draw.text((40, y), value, fill="#0F172A", font=font_bold)
        y += 36
        draw.line([(40, y), (img_width - 40, y)], fill="#E2E8F0", width=1)
        y += 16

    path = os.path.join(EDGE_DIR, case["file_name"])
    image.save(path)
    return path


def generate_all() -> list[str]:
    paths = []
    print(f"Generating {len(IMAGE_CASES)} edge-case images in '{EDGE_DIR}/'...\n")
    for case in IMAGE_CASES:
        path = create_edge_image(case)
        paths.append(path)
        print(f"  created {case['file_name']}")
    print(f"\nDone: {len(paths)} images.\n")
    return paths


def _compare(got: dict, expect: dict) -> list[str]:
    issues = []
    for key, expected in expect.items():
        actual = got.get(key)
        if actual != expected:
            issues.append(f"{key}: got={actual!r} expected={expected!r}")
    return issues


def test_images() -> tuple[int, int]:
    if pytesseract is None:
        print("FAIL: pytesseract not installed")
        return 0, 1

    print("=== OCR + Parser image tests ===\n")
    passed = failed = 0
    for case in IMAGE_CASES:
        path = os.path.join(EDGE_DIR, case["file_name"])
        if not os.path.exists(path):
            print(f"FAIL {case['file_name']}: image missing (run without --test-only first)")
            failed += 1
            continue

        text = pytesseract.image_to_string(Image.open(path), lang="eng")
        data = parse_ocr_text(text)
        issues = _compare(data, case["expect"])
        if issues:
            failed += 1
            print(f"FAIL {case['file_name']}")
            for issue in issues:
                print(f"      {issue}")
            print("      --- OCR text ---")
            for line in text.strip().splitlines()[:20]:
                print(f"      | {line}")
        else:
            passed += 1
            print(f"PASS {case['file_name']}")
    return passed, failed


def test_text_cases() -> tuple[int, int]:
    print("\n=== Parser text-only Urdu / mixed label tests ===\n")
    passed = failed = 0
    for case in TEXT_CASES:
        data = parse_ocr_text(case["ocr_text"])
        issues = _compare(data, case["expect"])
        if issues:
            failed += 1
            print(f"FAIL {case['name']}")
            for issue in issues:
                print(f"      {issue}")
        else:
            passed += 1
            print(f"PASS {case['name']}")
    return passed, failed


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate and test OCR edge-case images")
    parser.add_argument("--generate-only", action="store_true")
    parser.add_argument("--test-only", action="store_true")
    args = parser.parse_args()

    if not args.test_only:
        generate_all()
    if args.generate_only:
        return 0

    img_pass, img_fail = test_images()
    txt_pass, txt_fail = test_text_cases()

    total_pass = img_pass + txt_pass
    total_fail = img_fail + txt_fail
    total = total_pass + total_fail

    print("\n" + "=" * 50)
    print(f"SUMMARY: {total_pass}/{total} passed, {total_fail} failed")
    print(f"  images : {img_pass} pass / {img_fail} fail")
    print(f"  text   : {txt_pass} pass / {txt_fail} fail")
    print("=" * 50)

    return 1 if total_fail else 0


if __name__ == "__main__":
    sys.exit(main())
