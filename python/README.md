Older invoices have had more time since their due_date (their credit term ended well before AS_OF = 2025-12-31), so in real business most are already settled.
Purpose: generates synthetic UAE SME accounts-receivable data with known defects for testing.
How to run: python python/generate_ar_data.py (from repo root, da env) + reproducibility md5 check.
Settings & outputs: SEED, customer/invoice counts → writes 7 CSVs in data/raw/ (customers, sales_reps, invoices, invoice_lines, payments, credit_notes, crm_opportunities).
Answer key note: "An answer key exists (answer_key/defect_manifest.csv) and is not opened until test-effectiveness review."
