"""
Utility script to generate a blank customers.xlsx template.
Run once to create the file, then fill it in with real customer data.

Usage:
    python create_excel.py
    python create_excel.py --output data/my_customers.xlsx
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from config.documents import DOCUMENTS


def create_template(output_path: str = "data/customers.xlsx"):
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    columns = ["Name", "Email"] + list(DOCUMENTS.keys())

    # Sample rows so the structure is immediately clear
    sample_data = [
        {
            "Name": "Janez Novak",
            "Email": "janez.novak@example.com",
            **{col: "" for col in DOCUMENTS.keys()},
        },
        {
            "Name": "Maja Kovač",
            "Email": "maja.kovac@example.com",
            **{col: "" for col in DOCUMENTS.keys()},
        },
    ]

    df = pd.DataFrame(sample_data, columns=columns)
    df.to_excel(path, index=False)
    print(f"✅ Template created: {path}")
    print(f"   Columns: {', '.join(columns)}")
    print()
    print("Fill in the document columns with:")
    print("  TRUE / 1   — document received")
    print("  FALSE / 0 / empty — document missing")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate customers.xlsx template")
    parser.add_argument(
        "--output",
        default="data/customers.xlsx",
        help="Output path (default: data/customers.xlsx)",
    )
    args = parser.parse_args()
    create_template(args.output)
