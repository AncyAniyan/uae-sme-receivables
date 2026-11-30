-- 03_typed_ar.sql : typed tables. Dates arrive in two formats, so parse both explicitly.
DROP TABLE IF EXISTS ar.invoices;
CREATE TABLE ar.invoices AS
SELECT
  invoice_no, customer_id,
  CASE WHEN invoice_date ~ '^\d{4}-\d{2}-\d{2}$' THEN invoice_date::date
       WHEN invoice_date ~ '^\d{2}/\d{2}/\d{4}$' THEN to_date(invoice_date, 'DD/MM/YYYY')
  END                                      AS invoice_date,
  (invoice_date !~ '^\d{4}-\d{2}-\d{2}$')  AS date_format_fixed,
  due_date::date                           AS due_date,
  subtotal_aed::numeric(14,2)              AS subtotal_aed,
  vat_aed::numeric(14,2)                   AS vat_aed,
  total_aed::numeric(14,2)                 AS total_aed,
  currency
FROM ar_stg.invoices;

DROP TABLE IF EXISTS ar.payments;
CREATE TABLE ar.payments AS
SELECT payment_id, invoice_no, customer_id, payment_date::date AS payment_date,
       amount_aed::numeric(14,2) AS amount_aed, method, status
FROM ar_stg.payments;

DROP TABLE IF EXISTS ar.credit_notes;
CREATE TABLE ar.credit_notes AS
SELECT credit_note_no, invoice_no, customer_id, credit_date::date AS credit_date,
       amount_aed::numeric(14,2) AS amount_aed, reason
FROM ar_stg.credit_notes;

DROP TABLE IF EXISTS ar.customers;
CREATE TABLE ar.customers AS
SELECT customer_id, customer_name, emirate, trn, segment,
       credit_terms_days::int AS credit_terms_days, sales_rep_id
FROM ar_stg.customers;

