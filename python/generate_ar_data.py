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
# ---------- 2. Clean transactions ----------
invoices, lines, payments, credit_notes = [], [], [], []
payment_seq = 0
for n in range(1, N_INVOICES + 1):
    cust = random.choice(customers)
    invoice_no = f"INV-{100000 + n}"
    invoice_date = random_date(START, END)
    due_date = invoice_date + timedelta(days=cust["credit_terms_days"])
    subtotal = 0.0
    for line_no in range(1, random.randint(1, 5) + 1):
        qty = random.randint(1, 20)
        unit_price = round(random.uniform(20, 2000), 2)
        line_total = round(qty * unit_price, 2)
        subtotal += line_total
        lines.append({"invoice_no": invoice_no, "line_no": line_no, "qty": qty,
                      "unit_price_aed": unit_price, "line_total_aed": line_total})
    subtotal = round(subtotal, 2)
    vat = round(subtotal * VAT_RATE, 2)
    total = round(subtotal + vat, 2)
    invoices.append({"invoice_no": invoice_no, "customer_id": cust["customer_id"],
                     "invoice_date": invoice_date, "due_date": due_date,
                     "subtotal_aed": subtotal, "vat_aed": vat, "total_aed": total, "currency": "AED"})
    # payment behaviour: older invoices are more likely to be settled by the AS_OF date
    age_days = (AS_OF - invoice_date).days
    if age_days > 180:
        p_unpaid, p_partial, p_two = 0.03, 0.05, 0.10
    elif age_days > 90:
        p_unpaid, p_partial, p_two = 0.08, 0.10, 0.10
    else:
        p_unpaid, p_partial, p_two = 0.25, 0.12, 0.08
    r = random.random()
    if r < p_unpaid:                               # not paid yet
        planned = []
    elif r < p_unpaid + p_partial:                 # partly paid (disputed remainder stays open)
        planned = [(round(total * random.uniform(0.2, 0.8), 2), random.randint(0, 90))]
    elif r < p_unpaid + p_partial + p_two:         # two instalments
        first = round(total / 2, 2)
        planned = [(first, random.randint(0, 30)), (round(total - first, 2), random.randint(31, 75))]
    else:                                          # paid in full (early, on time or late)
        planned = [(total, random.randint(-10, 60))]
    for amount, delay in planned:
        pay_date = due_date + timedelta(days=delay)
        if pay_date > AS_OF:                       # cannot be in the future
            continue
        payment_seq += 1
        payments.append({"payment_id": f"P{payment_seq:06d}", "invoice_no": invoice_no,
                         "customer_id": cust["customer_id"], "payment_date": pay_date,
                         "amount_aed": amount, "method": random.choice(["Bank transfer", "Cheque", "Card"]),
                         "status": "Cleared"})
    if random.random() < 0.03:                     # ~3% of invoices get a credit note
        cn_amount = round(total * random.uniform(0.1, 1.0), 2)
        credit_notes.append({"credit_note_no": f"CN-{5000 + len(credit_notes) + 1}", "invoice_no": invoice_no,
                             "customer_id": cust["customer_id"],
                             "credit_date": min(invoice_date + timedelta(days=random.randint(1, 30)), AS_OF),
                             "amount_aed": cn_amount, "reason": random.choice(["Damaged goods", "Pricing error", "Returned goods"])})
opportunities = []
stages = ["Prospecting", "Qualified", "Proposal", "Negotiation", "Closed Won", "Closed Lost"]
for i in range(1, 1501):
    created = random_date(START, END)
    opportunities.append({"opportunity_id": f"OPP-{i:05d}", "customer_id": random.choice(customers)["customer_id"],
                          "sales_rep_id": f"R{random.randint(1, N_REPS):02d}", "stage": random.choice(stages),
                          "amount_aed": round(random.uniform(1000, 250000), 2), "created_date": created,
                          "expected_close_date": created + timedelta(days=random.randint(14, 120))})
invoices_df = pd.DataFrame(invoices)
lines_df = pd.DataFrame(lines)
payments_df = pd.DataFrame(payments)
credit_notes_df = pd.DataFrame(credit_notes)
opps_df = pd.DataFrame(opportunities)
