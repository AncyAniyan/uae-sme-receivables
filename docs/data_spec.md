# Order-to-Cash & Receivables Health (UAE SME) — Data Dictionary & Business Rules Specification

**Version:** 0.9 — Draft for review — 2026-11-26  
**Target Schemas:** PostgreSQL `ar_stg` (raw staging) & `ar` (curated/modeled)

---

## 1. `sales_reps.csv` (~10 rows)

* **Grain:** One row = one sales representative.
* **Keys:** **PK:** `sales_rep_id` | **FK:** None.

| Column | Type | Allowed Values / Range | Example |
| :--- | :--- | :--- | :--- |
| `sales_rep_id` | `VARCHAR(10)` | Unique, non-null (`REP-01` to `REP-10`) | `REP-03` |
| `rep_name` | `VARCHAR(100)` | Non-null string | `Tariq Al-Mansoori` |
| `region_emirate` | `VARCHAR(30)` | `{Dubai, Abu Dhabi, Sharjah, Ajman, Ras Al Khaimah, Fujairah, Umm Al Quwain}` | `Dubai` |
| `active_flag` | `BOOLEAN` | `{true, false}` | `true` |

**Business Rules:**
* `sales_rep_id` must be unique and non-null.
* Every `sales_rep_id` referenced in `customers.csv` and `crm_opportunities.csv` must exist in `sales_reps.csv`.

---

## 2. `customers.csv` (~415 rows)

* **Grain:** One row = one B2B customer account (raw file includes hidden duplicate customers under new IDs).
* **Keys:** **PK:** `customer_id` | **FK:** `sales_rep_id` $\to$ `sales_reps.sales_rep_id`.

| Column | Type | Allowed Values / Range | Example |
| :--- | :--- | :--- | :--- |
| `customer_id` | `VARCHAR(15)` | Unique, non-null (`CUST-0001`+) | `CUST-0142` |
| `customer_name` | `VARCHAR(150)` | Non-null company name | `Al Noor Building Materials LLC` |
| `emirate` | `VARCHAR(30)` | `{Dubai, Abu Dhabi, Sharjah, Ajman, Ras Al Khaimah, Fujairah, Umm Al Quwain}` | `Abu Dhabi` |
| `trn` | `CHAR(15)` | Exactly 15 numeric digits (UAE TRN typically starts with `100`) | `100482910300003` |
| `segment` | `VARCHAR(30)` | `{Enterprise, Mid-Market, SMB}` | `Mid-Market` |
| `credit_terms_days` | `INTEGER` | `{15, 30, 45, 60, 90}` | `30` |
| `sales_rep_id` | `VARCHAR(10)` | Must exist in `sales_reps.sales_rep_id` | `REP-03` |

**Business Rules:**
* **TRN format:** `trn` must be exactly 15 digits (`^[0-9]{15}$`).
* **Customer uniqueness:** 1 active `customer_id` per `trn` (and per normalized `customer_name` + `emirate`). Multiple `customer_id` values sharing the same `trn` indicate a hidden duplicate customer defect.
* **Credit terms:** `credit_terms_days` $> 0$ and within standard company tiers.

---

## 3. `invoices.csv` (~6,020 rows)

* **Grain:** One row = one customer tax invoice header.
* **Keys:** **PK:** `invoice_id` | **FK:** `customer_id` $\to$ `customers.customer_id`.

| Column | Type | Allowed Values / Range | Example |
| :--- | :--- | :--- | :--- |
| `invoice_id` | `VARCHAR(20)` | Unique, non-null (`INV-2025-0001`+) | `INV-2026-1048` |
| `customer_id` | `VARCHAR(15)` | Must exist in `customers.customer_id` | `CUST-0142` |
| `invoice_date` | `DATE` | Valid date $\le \text{AS\_OF}$ (raw CSV contains mixed date formats) | `2026-08-14` |
| `due_date` | `DATE` | Valid date $\ge \text{invoice\_date}$ | `2026-09-13` |
| `subtotal_aed` | `NUMERIC(12,2)` | $> 0.00$ | `12500.00` |
| `vat_aed` | `NUMERIC(12,2)` | $\ge 0.00$ | `625.00` |
| `total_aed` | `NUMERIC(12,2)` | $> 0.00$ | `13125.00` |
| `currency` | `CHAR(3)` | `{AED}` | `AED` |

**Business Rules:**
* **Uniqueness:** `invoice_id` must be unique (duplicate `invoice_id` rows are defects).
* **Currency:** `currency = 'AED'`. Non-AED rows (e.g., `USD`, `SAR`) are defects.
* **UAE VAT (5%):** $|\text{vat\_aed} - \text{ROUND}(\text{subtotal\_aed} \times 0.05,\ 2)| \le 0.01$.
* **Header arithmetic:** $\text{total\_aed} = \text{subtotal\_aed} + \text{vat\_aed}$.
* **Due date:** $\text{due\_date} = \text{invoice\_date} + \text{customers.credit\_terms\_days}$.
* **Line reconciliation:** $\text{subtotal\_aed} = \sum \text{invoice\_lines.line\_total\_aed}$ for the same `invoice_id`.
* **Date parsing:** Mixed string formats (e.g., `YYYY-MM-DD` and `DD/MM/YYYY`) must be normalized to ISO `DATE` during `ar_stg` $\to$ `ar` load.

---

## 4. `invoice_lines.csv` (~18,000 rows)

* **Grain:** One row = one line item on an invoice (~3 lines per invoice on average).
* **Keys:** **PK:** `invoice_line_id` (or composite `invoice_id` + `line_number`) | **FK:** `invoice_id` $\to$ `invoices.invoice_id`.

| Column | Type | Allowed Values / Range | Example |
| :--- | :--- | :--- | :--- |
| `invoice_line_id` | `VARCHAR(25)` | Unique, non-null (`INV-2026-1048-01`) | `INV-2026-1048-01` |
| `invoice_id` | `VARCHAR(20)` | Must exist in `invoices.invoice_id` | `INV-2026-1048` |
| `line_number` | `INTEGER` | Positive integer (`1, 2, 3...`) | `1` |
| `sku_or_item` | `VARCHAR(100)` | Non-null product/service description | `Industrial Steel Pipe 4m` |
| `qty` | `NUMERIC(10,2)` | $> 0$ | `25` |
| `unit_price_aed` | `NUMERIC(12,2)` | $> 0.00$ | `500.00` |
| `line_total_aed` | `NUMERIC(12,2)` | $> 0.00$ | `12500.00` |

**Business Rules:**
* **Line arithmetic:** $\text{line\_total\_aed} = \text{ROUND}(\text{qty} \times \text{unit\_price\_aed},\ 2)$.
* **Referential integrity:** Every `invoice_id` must match an existing header in `invoices.csv`, and every invoice must have at least 1 line.
* **Roll-up integrity:** $\sum \text{line\_total\_aed}$ per `invoice_id` must equal `invoices.subtotal_aed`.

---

## 5. `payments.csv` (~4,650 rows)

* **Grain:** One row = one payment transaction applied against an invoice.
* **Keys:** **PK:** `payment_id` | **FK:** `invoice_id` $\to$ `invoices.invoice_id`.

| Column | Type | Allowed Values / Range | Example |
| :--- | :--- | :--- | :--- |
| `payment_id` | `VARCHAR(20)` | Unique, non-null (`PAY-2026-0001`+) | `PAY-2026-3910` |
| `invoice_id` | `VARCHAR(20)` | Must exist in `invoices.invoice_id` | `INV-2026-1048` |
| `payment_date` | `DATE` | Valid date ($\text{invoice\_date} \le \text{payment\_date} \le \text{AS\_OF}$) | `2026-09-10` |
| `amount_aed` | `NUMERIC(12,2)` | $> 0.00$ | `13125.00` |
| `payment_method` | `VARCHAR(25)` | `{Bank Transfer, Cheque, PDC, Card, Cash}` | `Cheque` |
| `status` | `VARCHAR(15)` | `{Cleared, Bounced}` | `Cleared` |

**Business Rules:**
* **Referential integrity:** `invoice_id` must exist in `invoices.csv` (orphan payments pointing to non-existent invoices are defects).
* **Chronology:** $\text{payment\_date} \ge \text{invoices.invoice\_date}$ and $\text{payment\_date} \le \text{AS\_OF}$.
* **Cleared status:** Only payments with `status = 'Cleared'` reduce Open AR; `Bounced` cheques must be excluded from cleared totals and flagged.
* **No overpayment:** For any `invoice_id`, $\sum (\text{cleared payments}) + \sum (\text{credit\_notes}) \le \text{invoices.total\_aed}$.

---

## 6. `credit_notes.csv` (~180 rows)

* **Grain:** One row = one credit note reducing the balance of an invoice.
* **Keys:** **PK:** `credit_note_id` | **FK:** `invoice_id` $\to$ `invoices.invoice_id`.

| Column | Type | Allowed Values / Range | Example |
| :--- | :--- | :--- | :--- |
| `credit_note_id` | `VARCHAR(20)` | Unique, non-null (`CN-2026-0001`+) | `CN-2026-0042` |
| `invoice_id` | `VARCHAR(20)` | Must exist in `invoices.invoice_id` | `INV-2026-1048` |
| `credit_date` | `DATE` | Valid date ($\text{invoice\_date} \le \text{credit\_date} \le \text{AS\_OF}$) | `2026-08-20` |
| `amount_aed` | `NUMERIC(12,2)` | $> 0.00$ and $\le \text{invoices.total\_aed}$ | `525.00` |
| `reason` | `VARCHAR(50)` | `{Damaged Goods, Pricing Error, Return, Goodwill}` | `Pricing Error` |

**Business Rules:**
* **Referential integrity:** `invoice_id` must exist in `invoices.csv`.
* **Chronology:** $\text{credit\_date} \ge \text{invoices.invoice\_date}$ and $\text{credit\_date} \le \text{AS\_OF}$.
* **Balance cap:** Total credit notes plus cleared payments for an invoice cannot exceed `invoices.total_aed`.

---

## 7. `crm_opportunities.csv` (1,500 rows)

* **Grain:** One row = one B2B sales opportunity / quote in the CRM pipeline.
* **Keys:** **PK:** `opportunity_id` | **FK:** `customer_id` $\to$ `customers.customer_id`, `sales_rep_id` $\to$ `sales_reps.sales_rep_id`.

| Column | Type | Allowed Values / Range | Example |
| :--- | :--- | :--- | :--- |
| `opportunity_id` | `VARCHAR(20)` | Unique, non-null (`OPP-0001` to `OPP-1500`) | `OPP-0842` |
| `customer_id` | `VARCHAR(15)` | Must exist in `customers.customer_id` | `CUST-0142` |
| `sales_rep_id` | `VARCHAR(10)` | Must exist in `sales_reps.sales_rep_id` | `REP-03` |
| `stage` | `VARCHAR(25)` | `{Qualified, Proposal, Negotiation, Closed Won, Closed Lost}` | `Closed Won` |
| `amount_aed` | `NUMERIC(12,2)` | $> 0.00$ | `45000.00` |
| `created_date` | `DATE` | Valid date $\le \text{expected\_close\_date}$ | `2026-06-01` |
| `expected_close_date` | `DATE` | Valid date $\ge \text{created\_date}$ | `2026-07-15` |

**Business Rules:**
* **Win rate scope:** Only rows where `stage IN ('Closed Won', 'Closed Lost')` enter the Win Rate denominator.
* **Chronology:** $\text{expected\_close\_date} \ge \text{created\_date}$.
* **Amount validity:** $\text{amount\_aed} > 0$.
* **Customer alignment:** When joining to `invoices.csv` for pipeline-to-cash analysis, link via the deduplicated customer master so split duplicate `customer_id` accounts do not understate conversion.