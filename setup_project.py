import os

# Folders ki list
folders = [
    "core",
    "data",
    "gui",
    "screenshots",
    "exports",
    "db"
]

# Files aur unka initial starter comment
files = {
    "main.py": "# Entry point for the application\n",
    "config.py": "# Application configurations & Regex patterns\n",
    "requirements.txt": "paddlepaddle\npaddleocr\nopencv-python\npillow\npandas\nopenpyxl\ncustomtkinter\n",
    "core/__init__.py": "",
    "core/image_processor.py": "# OpenCV image preprocessing\n",
    "core/ocr_engine.py": "# PaddleOCR initialization and text extraction\n",
    "core/parser.py": "# Regex parsing logic for CNIC, Bike No, Token, Amount\n",
    "data/__init__.py": "",
    "data/database.py": "# SQLite database handler & MD5 hash check\n",
    "data/exporter.py": "# Excel report export logic\n",
    "gui/__init__.py": "",
    "gui/app_window.py": "# CustomTkinter GUI layout\n"
}

def create_project_structure():
    # 1. Create folders
    for folder in folders:
        os.makedirs(folder, exist_ok=True)
        print(f"📁 Created folder: {folder}")

    # 2. Create files
    for file_path, content in files.items():
        if not os.path.exists(file_path):
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)
            print(f"📄 Created file: {file_path}")

    print("\n✅ Project structure ban gaya hai! Ab 'setup_project.py' ko delete kar saktay hain.")

if __name__ == "__main__":
    create_project_structure()