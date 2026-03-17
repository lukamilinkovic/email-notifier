import re
import sys
import pandas as pd
from pathlib import Path
from config.documents import DOCUMENTS

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

def load_customers(filepath: str = "data/customers.xlsx") -> pd.DataFrame:
    path = Path(filepath)

    if not path.exists():
        print(f"❌ File not found: {filepath}")
        print("   Run 'python create_excel.py' to generate a blank template.")
        sys.exit(1)

    if path.suffix.lower() not in (".xlsx", ".xls"):
        print(f"❌ Unsupported file type: '{path.suffix}'. Please provide an .xlsx file.")
        sys.exit(1)

    try:
        df = pd.read_excel(path)
    except Exception as e:
        print(f"❌ Could not read Excel file: {e}")
        sys.exit(1)

    if df.empty:
        print(f"❌ The Excel file is empty: {filepath}")
        sys.exit(1)

    required_columns = ["Name", "Email"] + list(DOCUMENTS.keys())
    missing_cols = [c for c in required_columns if c not in df.columns]
    if missing_cols:
        print(f"❌ Missing columns in Excel: {', '.join(missing_cols)}")
        print(f"   Expected columns: {', '.join(required_columns)}")
        sys.exit(1)

    # Warn about rows with invalid or missing emails (don't abort — let main.py skip them)
    for i, row in df.iterrows():
        email = str(row.get("Email", "")).strip()
        name = str(row.get("Name", f"row {i+2}")).strip()
        if not email or email.lower() == "nan":
            print(f"⚠️  Row {i+2}: missing email for '{name}'")
        elif not EMAIL_RE.match(email):
            print(f"⚠️  Row {i+2}: invalid email '{email}' for '{name}' — will be skipped")

    return df


def get_missing_documents(row: pd.Series) -> list:
    """
    Returns list of document labels that are missing for this customer.
    - True      → received, no reminder
    - Empty/NaN → treated as received, no reminder
    - False     → missing, reminder sent
    - N/A       → not required, no reminder
    """
    return [
        label
        for col, label in DOCUMENTS.items()
        if not pd.isna(row[col])
        and str(row[col]).strip().upper() not in ("N/A", "NA", "NI POTREBNO")
        and not bool(row[col])
    ]