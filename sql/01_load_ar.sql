-- 01_load_ar.sql : staging tables for Project A (all text), then typed tables in schema ar
CREATE SCHEMA IF NOT EXISTS ar_stg;
CREATE SCHEMA IF NOT EXISTS ar;

DROP TABLE IF EXISTS ar_stg.customers, ar_stg.sales_reps, ar_stg.invoices, ar_stg.invoice_lines,
                     ar_stg.payments, ar_stg.credit_notes, ar_stg.crm_opportunities;
CREATE TABLE ar_stg.customers (customer_id text, customer_name text, emirate text, trn text,
                               segment text, credit_terms_days text, sales_rep_id text);
CREATE TABLE ar_stg.sales_reps (sales_rep_id text, rep_name text);
CREATE TABLE ar_stg.invoices (invoice_no text, customer_id text, invoice_date text, due_date text,
                              subtotal_aed text, vat_aed text, total_aed text, currency text);
CREATE TABLE ar_stg.invoice_lines (invoice_no text, line_no text, qty text, unit_price_aed text, line_total_aed text);
CREATE TABLE ar_stg.payments (payment_id text, invoice_no text, customer_id text, payment_date text,
                              amount_aed text, method text, status text);
CREATE TABLE ar_stg.credit_notes (credit_note_no text, invoice_no text, customer_id text, credit_date text,
                                  amount_aed text, reason text);
CREATE TABLE ar_stg.crm_opportunities (opportunity_id text, customer_id text, sales_rep_id text, stage text,
                                       amount_aed text, created_date text, expected_close_date text);

