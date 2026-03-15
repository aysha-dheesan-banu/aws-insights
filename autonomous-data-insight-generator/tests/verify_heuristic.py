import pandas as pd
import sys
import os
from pathlib import Path
from datetime import datetime, timezone

# Add project root to sys.path
ROOT = Path("c:/Users/Ayisha/Desktop/freelancing/aws/autonomous-data-insight-generator")
sys.path.insert(0, str(ROOT))

from run_pipeline_pandas import run

def test_salary_data_mapping():
    print("Testing heuristic mapping with Salary_Data.csv structure...")
    # This matches the user's file structure
    df = pd.DataFrame({
        "Age": [32, 28, 45],
        "Gender": ["Male", "Female", "Male"],
        "Education Level": ["Bachelor's", "Master's", "PhD"],
        "Job Title": ["Software Engineer", "Data Analyst", "Senior Manager"],
        "Years of Experience": [5, 3, 15],
        "Salary": [90000, 65000, 150000]
    })
    csv_path = "/tmp/test_salary_mapping.csv"
    df.to_csv(csv_path, index=False)
    
    try:
        report_path = run(csv_path)
        print(f"PASS: Salary_Data.csv processed successfully. Report: {report_path}")
        
        # Verify mapping results in the output
        import json
        report = json.loads(Path(report_path).read_text(encoding="utf-8"))
        insights = report["insights"]
        
        # Salary (90k + 65k + 150k = 305k)
        total_rev = insights["summary"]["total_revenue"]
        if total_rev == 305000.0:
            print(f"  - Total Revenue mapping correct: {total_rev}")
        else:
            print(f"  - ERROR: Total Revenue mapping incorrect: {total_rev}")
            
        # Top products (should be Job Titles)
        top_prod = insights["top_products"][0]["product"]
        if top_prod == "Senior Manager":
            print(f"  - Top Product (Job Title) mapping correct: {top_prod}")
        else:
            print(f"  - ERROR: Top Product mapping incorrect: {top_prod}")
            
    except Exception as e:
        print(f"FAIL: Heuristic mapping failed: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_salary_data_mapping()
