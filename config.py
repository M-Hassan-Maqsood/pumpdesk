# config.py
import os
import sys

# PyInstaller root folder selection (sys.executable returns the binary location)
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
    BUNDLE_DIR = getattr(sys, "_MEIPASS", BASE_DIR)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    BUNDLE_DIR = BASE_DIR

os.chdir(BASE_DIR)

SCREENSHOTS_DIR = os.path.join(BASE_DIR, "screenshots")
EXPORTS_DIR = os.path.join(BASE_DIR, "exports")
DB_DIR = os.path.join(BASE_DIR, "db")
DB_PATH = os.path.join(DB_DIR, "subsidy_data.db")

# Ensure directories exist outside _internal
for path in [SCREENSHOTS_DIR, EXPORTS_DIR, DB_DIR]:
    os.makedirs(path, exist_ok=True)

REGEX_PATTERNS = {
    "cnic": r'\b\d{5}[-]?\d{7}[-]?\d\b',
    "bike_no": r'\b[A-Za-z]{2,3}[-\s]?\d{3,4}\b',
    "amount": r'\b(500|3500)\b',
    "token": r'Token[:\s]*(\d+)'
}


def setup_tesseract():
    """
    Use bundled Tesseract when running the frozen zip build so users do not
    need to install tesseract-ocr manually. Falls back to system Tesseract
    when developing with `python main.py`.
    """
    import pytesseract

    bundled_bin = os.path.join(BUNDLE_DIR, "tesseract", "tesseract")
    bundled_tessdata = os.path.join(BUNDLE_DIR, "tesseract", "tessdata")
    bundled_lib = os.path.join(BUNDLE_DIR, "tesseract", "lib")

    if os.path.isfile(bundled_bin) and os.path.isdir(bundled_tessdata):
        pytesseract.pytesseract.tesseract_cmd = bundled_bin
        # Tesseract 5 on Debian/Ubuntu: TESSDATA_PREFIX = folder that contains eng.traineddata
        os.environ["TESSDATA_PREFIX"] = bundled_tessdata
        if os.path.isdir(bundled_lib):
            prev = os.environ.get("LD_LIBRARY_PATH", "")
            os.environ["LD_LIBRARY_PATH"] = bundled_lib + (os.pathsep + prev if prev else "")
        return "bundled"

    # Dev / system install
    for candidate in ("/usr/bin/tesseract", "/usr/local/bin/tesseract"):
        if os.path.isfile(candidate):
            pytesseract.pytesseract.tesseract_cmd = candidate
            break
    return "system"