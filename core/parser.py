# core/parser.py
import re
from datetime import datetime

# Month abbreviations to block them from being extracted as vehicle city codes
MONTH_ABBRS = {'JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'}

# English + Urdu field labels (OCR may also mangle Urdu; number patterns remain the fallback)
CNIC_LABEL = r'(?:CNIC|ID\s*Card|IDCard|Identity\s*Card|شناختی\s*کارڈ|آئی\s*ڈی\s*کارڈ|شناختی)'
# Label must start a line (avoids matching "Token"/"Ref" inside titles/sentences).
# Bare "ID" allowed only as "ID:", not "ID Card".
TOKEN_LABEL = (
    r'(?:^|\n)\s*(?:Token(?:\s*Number)?|Ref(?:erence)?|\bID\b(?!\s*Card)|'
    r'ٹوکن(?:\s*نمبر)?|توکن)\s*:?'
)
VEHICLE_LABEL = (
    r'(?:Vehicle(?:\s*No)?|Bike(?:\s*No)?|Vechile|Vichel|'
    r'Sa[vw]a(?:ri|re)(?:\s*No)?|'  # Sawari, Saware, Savari, Savare
    r'گاڑی(?:\s*کا)?\s*نمبر|گاڑی\s*نمبر|سواری(?:\s*نمبر)?|ویکیل)'
)
AMOUNT_LABEL = r'(?:Rs\.?|Amount|رقم|ادائیگی)'


def standardize_datetime(dt_str, default_year=None):
    """
    Tamam date formats ko ek hi standard 'YYYY-MM-DD HH:MM:SS' format me convert karta hai.
    Incomplete dates (bina year, e.g. '15-Oct 15:20') current/default year se complete hote hain.
    """
    if not dt_str:
        return None
    dt_str = re.sub(r'\s+', ' ', dt_str.strip())
    year = default_year or datetime.now().year

    full_formats = [
        "%d-%b-%Y %I:%M %p",       # 15-Oct-2026 04:15 PM
        "%d-%b-%Y %H:%M:%S",       # 15-Oct-2026 16:15:00
        "%d-%b-%Y %H:%M",          # 15-Oct-2026 16:15
        "%Y-%m-%d %H:%M:%S",       # 2026-10-12 18:45:00
        "%Y-%m-%d %H:%M",          # 2026-10-12 18:45
        "%d/%m/%Y %H:%M:%S",       # 05/10/2026 09:15:00
        "%d/%m/%Y %H:%M",          # 05/10/2026 09:15
        "%d/%m/%Y %I:%M %p",       # 05/10/2026 09:15 AM
        "%d-%m-%Y %H:%M:%S",
        "%d-%m-%Y %H:%M",
        "%d-%m-%Y %I:%M %p",
        "%m/%d/%Y %H:%M:%S",
        "%m/%d/%Y %H:%M",
        "%Y/%m/%d %H:%M:%S",
        "%Y/%m/%d %H:%M",
    ]

    for fmt in full_formats:
        try:
            dt = datetime.strptime(dt_str, fmt)
            return dt.strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            pass

    # Incomplete: day-month + time, year missing (e.g. 15-Oct 15:20, 15/10 09:15)
    incomplete_formats = [
        "%d-%b %H:%M",             # 15-Oct 15:20
        "%d-%b %I:%M %p",          # 15-Oct 03:20 PM
        "%d/%m %H:%M",             # 15/10 15:20
        "%d/%m %I:%M %p",          # 15/10 03:20 PM
        "%d-%m %H:%M",             # 15-10 15:20
        "%d-%m %I:%M %p",          # 15-10 03:20 PM
        "%d %b %H:%M",             # 15 Oct 15:20
        "%d %b %I:%M %p",          # 15 Oct 03:20 PM
    ]
    for fmt in incomplete_formats:
        try:
            dt = datetime.strptime(dt_str, fmt).replace(year=year)
            return dt.strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            pass

    return None


def _format_plate(city, year, number, suffix=None):
    plate = f"{city.upper()}-{year}-{number}"
    if suffix:
        plate += f" {suffix.upper()}"
    return plate


def _format_plate_short(city, number, suffix=None):
    plate = f"{city.upper()}-{number}"
    if suffix:
        plate += f" {suffix.upper()}"
    return plate


def parse_ocr_text(ocr_text):
    """
    OCR Text se CNIC, Vehicle No, Amount, Token aur Receipt Date & Time extract karta hai.
    English aur Urdu labels dono support karta hai; incomplete dates ko year se complete karta hai.
    """
    data = {
        'cnic': 'N/A',
        'bike_no': 'N/A',
        'amount': 'N/A',
        'token': 'N/A',
        'receipt_date': None,
        'status': 'Success'
    }

    clean_cnic_digits = ""

    # 1. CNIC Extraction (Priority 1: Label-based EN/UR, Priority 2: Pattern match)
    # Allow OCR spaces inside the number (e.g. 37405-99887 76-3).
    label_cnic = re.search(
        rf'{CNIC_LABEL}[^\d]*((?:\d[\s\-_–—/.]*){{12,18}}\d)',
        ocr_text,
        re.IGNORECASE,
    )
    if label_cnic:
        digits_only = re.sub(r'[^\d]', '', label_cnic.group(1))
        if len(digits_only) >= 13:
            clean_cnic_digits = digits_only[:13]
            data['cnic'] = f"{clean_cnic_digits[:5]}-{clean_cnic_digits[5:12]}-{clean_cnic_digits[12]}"

    if data['cnic'] == 'N/A':
        cnic_match = re.search(r'\b(?:\d[\s\-_–—/.]*){12,18}\d\b', ocr_text)
        if cnic_match:
            clean_cnic_digits = re.sub(r'[^\d]', '', cnic_match.group(0))
            if len(clean_cnic_digits) >= 13:
                clean_cnic_digits = clean_cnic_digits[:13]
                data['cnic'] = f"{clean_cnic_digits[:5]}-{clean_cnic_digits[5:12]}-{clean_cnic_digits[12]}"
            else:
                clean_cnic_digits = ""

    # 2. Receipt Date & Time (full + incomplete without year)
    date_patterns = [
        r'\b(\d{1,2}[-/\s](?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[-/\s]\d{2,4}\s+\d{1,2}:\d{2}(?::\d{2})?\s*(?:AM|PM)?)\b',
        r'\b(\d{4}[-/.]\d{1,2}[-/.]\d{1,2}\s+\d{1,2}:\d{2}(?::\d{2})?)\b',
        r'\b(\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}\s+\d{1,2}:\d{2}(?::\d{2})?\s*(?:AM|PM)?)\b',
        # Incomplete: no year
        r'\b(\d{1,2}[-/\s](?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{1,2}:\d{2}(?:\s*(?:AM|PM))?)\b',
        r'\b(\d{1,2}[-/.]\d{1,2}\s+\d{1,2}:\d{2}(?:\s*(?:AM|PM))?)\b',
    ]
    for pattern in date_patterns:
        dt_match = re.search(pattern, ocr_text, re.IGNORECASE)
        if dt_match:
            standardized = standardize_datetime(dt_match.group(1))
            if standardized:
                data['receipt_date'] = standardized
                break

    # 3. Vehicle Plate Extraction
    # Prefer value near vehicle labels when present (EN/UR), then global plate patterns.
    vehicle_region = ocr_text
    label_vehicle = re.search(
        rf'{VEHICLE_LABEL}[^\nA-Z0-9]*([A-Z0-9][A-Z0-9 \-]{{3,20}})',
        ocr_text,
        re.IGNORECASE,
    )
    if label_vehicle:
        vehicle_region = label_vehicle.group(1) + "\n" + ocr_text

    # Pattern A: 3-part with separators (e.g., LEB-15-9988, LEA 18 9081)
    p3_matches = re.finditer(
        r'\b([A-Z]{2,3})[- \t]+(\d{2})[- \t]+(\d{3,4})[ \t]*([A-Z])?\b',
        vehicle_region,
        re.IGNORECASE,
    )
    for m in p3_matches:
        p1, p2, p3, p4 = m.groups()
        if p1.upper() not in MONTH_ABBRS:
            data['bike_no'] = _format_plate(p1, p2, p3, p4)
            break

    # Pattern B: compact old format without separators (e.g., LEA189081, MN182965A)
    if data['bike_no'] == 'N/A':
        compact_old = re.finditer(
            r'\b([A-Z]{2,3})(\d{2})(\d{3,4})([A-Z])?\b',
            vehicle_region,
            re.IGNORECASE,
        )
        for m in compact_old:
            p1, p2, p3, p4 = m.groups()
            if p1.upper() not in MONTH_ABBRS:
                data['bike_no'] = _format_plate(p1, p2, p3, p4)
                break

    # Pattern C: 2-part (e.g., ICT-8890 A, RLP-2044, ICT8890)
    if data['bike_no'] == 'N/A':
        p2_matches = re.finditer(
            r'\b([A-Z]{2,3})[- \t]*(\d{3,4})[ \t]*([A-Z])?\b',
            vehicle_region,
            re.IGNORECASE,
        )
        for m in p2_matches:
            p1, p2, p3 = m.groups()
            if p1.upper() not in MONTH_ABBRS:
                data['bike_no'] = _format_plate_short(p1, p2, p3)
                break

    # 4. Amount Extraction (value may be on the next line)
    amount_match = re.search(
        rf'{AMOUNT_LABEL}[^\d]{{0,20}}?(\d{{2,6}})\b',
        ocr_text,
        re.IGNORECASE,
    )
    if amount_match:
        data['amount'] = amount_match.group(1)

    # 5. Token Extraction (EN/UR labels; allow blank lines between label and value)
    token_match = re.search(
        rf'{TOKEN_LABEL}[^\d]{{0,40}}?(\d{{5,10}})\b',
        ocr_text,
        re.IGNORECASE | re.MULTILINE,
    )
    if token_match:
        data['token'] = token_match.group(1)
    else:
        # Fallback: remove full CNIC values only (never partial digit chunks)
        masked_text = ocr_text
        if data['cnic'] != 'N/A':
            masked_text = masked_text.replace(data['cnic'], ' ')
        if clean_cnic_digits:
            masked_text = masked_text.replace(clean_cnic_digits, ' ')
        masked_text = re.sub(
            r'\b\d{5}[\s\-_–—/.]{0,2}\d{7}[\s\-_–—/.]{0,2}\d\b',
            ' ',
            masked_text,
        )

        digits = re.findall(r'\b\d{5,10}\b', masked_text)
        for d in digits:
            if clean_cnic_digits and d in clean_cnic_digits:
                continue
            if d == data['amount']:
                continue
            data['token'] = d
            break

    return data
