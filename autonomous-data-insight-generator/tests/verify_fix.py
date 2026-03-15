import pandas as pd
import sys
from pathlib import Path

# Add project root to sys.path
ROOT = Path("c:/Users/Ayisha/Desktop/freelancing/aws/autonomous-data-insight-generator")
sys.path.insert(0, str(ROOT))

from run_pipeline_pandas import run

def test_missing_revenue():
    print("Testing missing 'revenue' column...")
    df = pd.DataFrame({
        "sale_id": ["S1"],
        "sale_date": ["2024-01-01"],
        "product": ["Tester"],
        "category": ["Test"],
        "region": ["East"],
        "units_sold": [10],
        "unit_price": [100.0]
        # 'revenue' is missing
    })
    csv_path = "/tmp/test_missing_revenue.csv"
    df.to_csv(csv_path, index=False)
    
    try:
        run(csv_path)
        print("FAIL: Expected ValueError but pipeline ran successfully.")
    except ValueError as e:
        print(f"PASS: Caught expected error: {e}")
    except Exception as e:
        print(f"FAIL: Caught unexpected exception: {type(e).__name__}: {e}")

def test_valid_csv():
    print("\nTesting valid CSV...")
    df = pd.DataFrame({
        "sale_id": ["S1"],
        "sale_date": ["2024-01-01"],
        "product": ["Tester"],
        "category": ["Test"],
        "region": ["East"],
        "units_sold": [10],
        "unit_price": [100.0],
        "revenue": [1000.0]
    })
    csv_path = "/tmp/test_valid.csv"
    df.to_csv(csv_path, index=False)
    
    try:
        run(csv_path)
        print("PASS: Valid CSV processed successfully.")
    except Exception as e:
        print(f"FAIL: Valid CSV failed processing: {type(e).__name__}: {e}")

if __name__ == "__main__":
    test_missing_revenue()
    test_valid_csv()
