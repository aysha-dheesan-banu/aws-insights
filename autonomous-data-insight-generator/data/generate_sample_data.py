"""
Generate a realistic sample sales dataset for testing the pipeline.
Intentionally includes duplicates, nulls, and anomalies.
"""
import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta

random.seed(42)
np.random.seed(42)

REGIONS = ["North", "South", "East", "West", "Central"]
PRODUCTS = ["Laptop", "Phone", "Tablet", "Monitor", "Keyboard", "Mouse", "Headset", "Webcam"]
CATEGORIES = {"Laptop": "Computing", "Phone": "Mobile", "Tablet": "Mobile",
               "Monitor": "Computing", "Keyboard": "Accessories",
               "Mouse": "Accessories", "Headset": "Audio", "Webcam": "Video"}

def random_date(start, days=90):
    return start + timedelta(days=random.randint(0, days))

start_date = datetime(2024, 1, 1)
rows = []

for _ in range(1000):
    product = random.choice(PRODUCTS)
    region = random.choice(REGIONS)
    sale_date = random_date(start_date)
    units = random.randint(1, 50)
    price = round(random.uniform(10, 1500), 2)
    revenue = round(units * price, 2)

    # inject anomalies (~3%)
    if random.random() < 0.03:
        revenue = revenue * random.choice([10, 15, 20])

    rows.append({
        "sale_id": f"S{random.randint(10000, 99999)}",
        "sale_date": sale_date.strftime("%Y-%m-%d"),
        "product": product,
        "category": CATEGORIES[product],
        "region": region,
        "units_sold": units,
        "unit_price": price,
        "revenue": revenue,
        "sales_rep": f"Rep_{random.randint(1, 20)}",
        "customer_segment": random.choice(["Enterprise", "SMB", "Consumer"]),
    })

df = pd.DataFrame(rows)

# inject nulls (~5%)
for col in ["revenue", "units_sold", "region"]:
    null_idx = df.sample(frac=0.05).index
    df.loc[null_idx, col] = np.nan

# inject duplicates (~2%)
dupes = df.sample(frac=0.02)
df = pd.concat([df, dupes], ignore_index=True)

df.to_csv("sales_data.csv", index=False)
print(f"Dataset created: {len(df)} rows, {df.columns.tolist()}")
print(df.head(3).to_string())
