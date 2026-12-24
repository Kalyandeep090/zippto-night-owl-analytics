import json
import pandas as pd

print("=== cost_sheet.json ===")
with open("data/raw/cost_sheet.json", "r", encoding="utf-8") as f:
    print(json.dumps(json.load(f), indent=2))

print("\n=== cost_rider_by_hour.csv ===")
print(pd.read_csv("data/raw/cost_rider_by_hour.csv").to_string(index=False))

orders = pd.read_csv("data/raw/orders.csv", low_memory=False)
print("\n=== orders.csv AUDIT ===")
print("Total raw rows:", len(orders))
print("Exact full-row duplicates:", orders.duplicated().sum())
print("Duplicate order_id (across all statuses):", orders.duplicated(subset=["order_id"]).sum())

print("\nUnique status values:")
print(orders["status"].value_counts(dropna=False))

print("\nUnique source_system values:")
print(orders["source_system"].value_counts(dropna=False))

print("\nUnique is_test values:")
print(orders["is_test"].value_counts(dropna=False))

print("\nUnique city spellings (raw):")
print(orders["city"].value_counts(dropna=False))

print("\nTimestamps ending with 'Z' (UTC marker):")
print(orders["created_at"].astype(str).str.endswith("Z").value_counts())

print("\nCross-tab: source_system vs ends_with_Z:")
print(pd.crosstab(orders["source_system"], orders["created_at"].astype(str).str.endswith("Z")))

print("\nSample REFUNDED rows:")
print(orders[orders["status"] == "REFUNDED"].head(5).to_string())

print("\nSample is_test == True rows:")
print(orders[orders["is_test"] == True].head(5).to_string())

print("\n=== stores.csv ===")
stores = pd.read_csv("data/raw/stores.csv")
print(stores.groupby(["city", "night_enabled"]).size())
