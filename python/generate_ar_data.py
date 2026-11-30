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
manifest = []


def log(defect_type, table, key, detail):
    manifest.append({"defect_type": defect_type, "table": table, "key": key, "detail": detail})


# D1: exact duplicate invoice rows (system posted the same invoice twice)
dup_rows = invoices_df.sample(20, random_state=SEED)
for k in dup_rows["invoice_no"]:
    log("D1_duplicate_invoice", "invoices", k, "row appears twice")
invoices_df = pd.concat([invoices_df, dup_rows], ignore_index=True)

# D2: wrong VAT (0% or 10% instead of 5%)
idx = invoices_df.drop_duplicates("invoice_no").sample(30, random_state=SEED + 1).index
for i in idx:
    wrong_rate = random.choice([0.0, 0.10])
    invoices_df.loc[i, "vat_aed"] = round(invoices_df.loc[i, "subtotal_aed"] * wrong_rate, 2)
    invoices_df.loc[i, "total_aed"] = round(invoices_df.loc[i, "subtotal_aed"] + invoices_df.loc[i, "vat_aed"], 2)
    log("D2_wrong_vat", "invoices", invoices_df.loc[i, "invoice_no"], f"VAT rate {wrong_rate:.0%}")

# D3: payment dated before its invoice
inv_dates = invoices_df.drop_duplicates("invoice_no").set_index("invoice_no")["invoice_date"]
idx = payments_df.sample(15, random_state=SEED + 2).index
for i in idx:
    inv_date = inv_dates[payments_df.loc[i, "invoice_no"]]
    payments_df.loc[i, "payment_date"] = inv_date - timedelta(days=random.randint(1, 20))
    log("D3_payment_before_invoice", "payments", payments_df.loc[i, "payment_id"], "payment_date < invoice_date")

# D4: overpayment (payment bigger than the invoice total)
inv_totals = invoices_df.drop_duplicates("invoice_no").set_index("invoice_no")["total_aed"]
idx = payments_df.drop(index=idx).sample(10, random_state=SEED + 3).index
for i in idx:
    payments_df.loc[i, "amount_aed"] = round(inv_totals[payments_df.loc[i, "invoice_no"]] * random.uniform(1.1, 1.5), 2)
    log("D4_overpayment", "payments", payments_df.loc[i, "payment_id"], "amount > invoice total")

# D5: orphan payments (point to invoice numbers that do not exist)
for j in range(10):
    payment_seq += 1
    pid = f"P{payment_seq:06d}"
    payments_df = pd.concat([payments_df, pd.DataFrame([{
        "payment_id": pid, "invoice_no": f"INV-{900000 + j}", "customer_id": random.choice(customers)["customer_id"],
        "payment_date": random_date(START, AS_OF), "amount_aed": round(random.uniform(500, 20000), 2),
        "method": "Bank transfer", "status": "Cleared"}])], ignore_index=True)
    log("D5_orphan_payment", "payments", pid, "invoice_no not in invoices")

# D6: bounced cheques that are still in the payments file
cheques = payments_df[payments_df["method"] == "Cheque"].sample(10, random_state=SEED + 4).index
for i in cheques:
    payments_df.loc[i, "status"] = "Bounced"
    log("D6_bounced_cheque", "payments", payments_df.loc[i, "payment_id"], "status Bounced - must not reduce AR")

# D7: currency not AED on a few invoices
idx = invoices_df.drop_duplicates("invoice_no").sample(10, random_state=SEED + 5).index
for i in idx:
    invoices_df.loc[i, "currency"] = "USD"
    log("D7_wrong_currency", "invoices", invoices_df.loc[i, "invoice_no"], "currency USD in an AED-only ledger")

# D8: the same customer entered twice with a slightly different name (new ID, same TRN)
for c in random.sample(customers, 15):
    variant = dict(c)
    variant["customer_id"] = f"C{9000 + len(manifest):04d}"
    variant["customer_name"] = c["customer_name"].replace(",", "").replace(" and ", " & ") + " L.L.C."
    customers_df = pd.concat([customers_df, pd.DataFrame([variant])], ignore_index=True)
    log("D8_duplicate_customer", "customers", variant["customer_id"], f"same TRN as {c['customer_id']}")

# D9: mixed date formats in the invoice file (some rows DD/MM/YYYY instead of YYYY-MM-DD)
invoices_df["invoice_date"] = invoices_df["invoice_date"].astype(str)
idx = invoices_df.sample(40, random_state=SEED + 6).index
for i in idx:
    y, m, d = invoices_df.loc[i, "invoice_date"].split("-")
    invoices_df.loc[i, "invoice_date"] = f"{d}/{m}/{y}"
    log("D9_date_format", "invoices", invoices_df.loc[i, "invoice_no"], "invoice_date written as DD/MM/YYYY")

# ---------- 4. Write files ----------
reps.to_csv("data/raw/sales_reps.csv", index=False)
customers_df.to_csv("data/raw/customers.csv", index=False)
invoices_df.sample(frac=1, random_state=SEED).to_csv("data/raw/invoices.csv", index=False)   # shuffled rows
lines_df.to_csv("data/raw/invoice_lines.csv", index=False)
payments_df.to_csv("data/raw/payments.csv", index=False)
credit_notes_df.to_csv("data/raw/credit_notes.csv", index=False)
opps_df.to_csv("data/raw/crm_opportunities.csv", index=False)
pd.DataFrame(manifest).to_csv("answer_key/defect_manifest.csv", index=False)

print("Rows written:")
for name in ["customers", "sales_reps", "invoices", "invoice_lines", "payments", "credit_notes", "crm_opportunities"]:
    print(f"  {name:18s} {len(pd.read_csv(f'data/raw/{name}.csv')):>7,}")
print(f"  defects injected   {len(manifest):>7,}  (see answer_key/ - do not open yet)")
print(f"  defects injected...")
