# PumpDesk

PumpDesk is a desktop app for petrol subsidy receipts. It reads screenshot images, extracts CNIC, vehicle number, amount, token, and date, then lets you review the records and export them to Excel.

## Features

- Process receipt screenshots with OCR
- Table view with search, date filters, and pagination
- Edit or delete records
- Export filtered data to Excel
- Local SQLite storage (data stays on the computer)

## Requirements

- Linux (for the packaged build)
- Python 3.12 (if running from source)
- Tesseract OCR (only needed when running from source)

```bash
sudo apt install tesseract-ocr
```

## Run from source

```bash
cd ocr
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

## How to use

1. Click **Screenshots** and put receipt images in that folder.
2. Click **Process screenshots**.
3. Check the table. Use **Edit** if a field is wrong.
4. Click **Export Excel**.
5. Click **Exports** to open the Excel folder.

Records are saved in `db/subsidy_data.db`.

## Build a shareable Linux app

```bash
source .venv/bin/activate
rm -rf build dist
pyinstaller PetrolSubsidyOCR.spec
```

The packaged app is in `dist/PetrolSubsidyOCR/`. Zip that folder to share it. The packaged build already includes Tesseract.

## Project layout

- `main.py` — app start
- `gui/` — window and buttons
- `core/` — OCR and field parsing
- `db/` — database code
- `assets/` — icon and how-to text
- `requirements.txt` — Python packages

## Notes

- This repo is the source code. Do not commit `.venv`, `build/`, `dist/`, the local database, Excel exports, or receipt images.
- The Linux zip does not run on Windows.
