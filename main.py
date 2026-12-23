# main.py
from config import setup_tesseract
from gui.app_window import SubsidyApp
from db.database import init_db

if __name__ == "__main__":
    setup_tesseract()
    init_db()
    app = SubsidyApp()
    app.mainloop()