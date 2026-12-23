# Excel report export logic
# data/exporter.py
import sqlite3
import pandas as pd
import os
from config import DB_PATH, EXPORTS_DIR

def export_to_excel():
    """SQLite records ko clean Excel report mein export karta hai."""
    if not os.path.exists(DB_PATH):
        print("❌ Database missing!")
        return None

    conn = sqlite3.connect(DB_PATH)
    query = "SELECT file_name, cnic, bike_no, amount, token, status, timestamp FROM records"
    df = pd.read_sql_query(query, conn)
    conn.close()

    if df.empty:
        return None

    df.columns = ["File Name", "CNIC", "Vehicle / Bike No", "Amount (Rs)", "Token No", "Status", "Timestamp"]
    export_path = os.path.join(EXPORTS_DIR, "Petrol_Subsidy_Report.xlsx")
    df.to_excel(export_path, index=False)
    return export_path