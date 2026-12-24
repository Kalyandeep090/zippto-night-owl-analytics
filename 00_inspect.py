import os
import pandas as pd

RAW_DIR = "data/raw"

for root, _, files in os.walk(RAW_DIR):
    for f in sorted(files):
        path = os.path.join(root, f)
        print("=" * 60)
        print(f"FILE: {path}")
        if f.endswith(".csv"):
            df = pd.read_csv(path, low_memory=False)
            print(f"Shape: {df.shape}")
            print("Columns:", list(df.columns))
            print("Nulls:\n", df.isna().sum()[df.isna().sum() > 0])
            print("Sample:\n", df.head(3).to_string())
        elif f.endswith((".md", ".txt")):
            with open(path, "r", encoding="utf-8", errors="ignore") as fh:
                print(fh.read()[:2000])
        elif f.endswith((".xlsx", ".xls")):
            xl = pd.ExcelFile(path)
            print("Sheets:", xl.sheet_names)
            for s in xl.sheet_names:
                df = xl.parse(s)
                print(f"  Sheet '{s}': shape={df.shape}, cols={list(df.columns)}")
                print(df.head(5).to_string())
