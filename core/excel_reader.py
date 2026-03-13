import sys
import pandas as pd
from pathlib import Path
from config.documents import DOCUMENTS


def load_customers(filepath: str = "data/customers.xlsx") -> pd.DataFrame:
    path = Path(filepath)
    if not path.exists():
        print(f"❌ File not found: {filepath}")
        sys.exit(1)

    df = pd.read_excel(path)

    required_columns = ["Name", "Email"] + list(DOCUMENTS.keys())
    missing_cols = [c for c in required_columns if c not in df.columns]
    if missing_cols:
        print(f"❌ Missing columns in Excel: {', '.join(missing_cols)}")
        sys.exit(1)

    return df


def get_missing_documents(row: pd.Series) -> list:
    """Return list of human-readable document labels that are missing for this row."""
    return [
        label
        for col, label in DOCUMENTS.items()
        if pd.isna(row[col]) or not bool(row[col])
    ]
