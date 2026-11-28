"""
generate_ar_data.py
Creates a synthetic (fake) receivables dataset for a UAE trading company, then injects
known data defects and writes a hidden "answer key" listing every defect.
Run:   python generate_ar_data.py
Output:
  data/raw/*.csv                      <- the files you will analyse
  answer_key/defect_manifest.csv      <- DO NOT OPEN until Day 57 (it lists the injected defects)
"""
import os
import random
from datetime import date, timedelta
import pandas as pd
from faker import Faker
# ---------------- settings you may change ----------------
SEED = 2026                     # same seed = same data every time (reproducible)
N_CUSTOMERS = 400
N_REPS = 10
N_INVOICES = 6000
START = date(2024, 1, 1)        # first invoice date
END = date(2025, 12, 31)        # last invoice date
AS_OF = date(2025, 12, 31)      # "today" for the business: no payment can be after this
VAT_RATE = 0.05                 # UAE VAT
EMIRATES = ["Dubai", "Abu Dhabi", "Sharjah", "Ajman", "Umm Al Quwain", "Ras Al Khaimah", "Fujairah"]
SEGMENTS = ["Retail", "Wholesale", "Hospitality", "Construction", "Healthcare"]
CREDIT_TERMS = [15, 30, 45, 60, 90]
# ----------------------------------------------------------
random.seed(SEED)
Faker.seed(SEED)
fake = Faker()
os.makedirs("data/raw", exist_ok=True)
os.makedirs("answer_key", exist_ok=True)
def random_date(start, end):
    return start + timedelta(days=random.randint(0, (end - start).days))
# ---------- 1. Clean master data ----------
reps = pd.DataFrame([{"sales_rep_id": f"R{i:02d}", "rep_name": fake.name()} for i in range(1, N_REPS + 1)])
customers = []
for i in range(1, N_CUSTOMERS + 1):
    customers.append({
        "customer_id": f"C{i:04d}",
        "customer_name": fake.company(),
        "emirate": random.choice(EMIRATES),
        "trn": "100" + "".join(random.choices("0123456789", k=12)),   # 15-digit tax registration number
        "segment": random.choice(SEGMENTS),
        "credit_terms_days": random.choice(CREDIT_TERMS),
        "sales_rep_id": f"R{random.randint(1, N_REPS):02d}",
    })
customers_df = pd.DataFrame(customers)

