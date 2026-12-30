-- Build the clean transaction table from staged ledger rows.
-- Input: stg_ledger with source_file, source_row_number, status and original columns.
-- Names, mobile numbers and villages are deliberately excluded.
CREATE OR REPLACE TABLE fact_transaction AS
SELECT
  concat(source_file, ':', CAST(source_row_number AS VARCHAR)) AS source_row_key,
  source_file, source_row_number, trim(TXN_NO) AS transaction_id,
  coalesce(try_strptime(trim(TXN_DATE), ['%Y-%m-%d','%d/%m/%Y','%d-%m-%Y','%d.%m.%Y','%d-%b-%y','%d-%B-%y','%d/%m/%y','%d-%m-%y'])::DATE) AS transaction_date,
  CASE lower(trim(TYPE)) WHEN 'pur' THEN 'purchase' WHEN 'purchase' THEN 'purchase' WHEN 'kharid' THEN 'purchase' WHEN 'bikri' THEN 'sale' WHEN 'sale' THEN 'sale' WHEN 'nikasi-sale' THEN 'sale' ELSE NULL END AS transaction_type,
  nullif(trim(PARTY_CODE), '') AS party_code,
  CASE WHEN trim(VARIETY) = '3797?' THEN '3797' ELSE trim(VARIETY) END AS variety,
  CASE WHEN lower(trim(GRADE)) IN ('gulla','big','bada') THEN 'Gulla' WHEN lower(trim(GRADE)) IN ('medium','gola') THEN 'Medium' WHEN lower(trim(GRADE)) IN ('kirri','small','chhatta') THEN 'Kirri' ELSE trim(GRADE) END AS grade,
  try_cast(replace(trim(QTY), ',', '') AS DECIMAL(18,4)) * CASE lower(trim(UNIT)) WHEN 'bags' THEN 0.5 WHEN 'kg' THEN 0.01 WHEN 'qtl' THEN 1.0 ELSE NULL END AS quantity_qtl,
  try_cast(replace(trim(RATE), ',', '') AS DECIMAL(18,4)) * CASE WHEN try_cast(replace(trim(RATE), ',', '') AS DECIMAL(18,4)) < 100 THEN 100.0 ELSE 1.0 END AS rate_per_qtl,
  try_cast(replace(trim(AMOUNT), ',', '') AS DECIMAL(18,2)) AS amount_inr,
  nullif(trim(MARKET), '') AS market,
  try_strptime(nullif(trim(PAY_DATE), ''), ['%Y-%m-%d','%d/%m/%Y','%d-%m-%Y','%d.%m.%Y','%d-%b-%y','%d-%B-%y','%d/%m/%y','%d-%m-%y'])::DATE AS payment_date,
  CASE WHEN upper(trim(CHAMBER)) = 'IV' THEN '4' WHEN regexp_matches(upper(trim(CHAMBER)), '^CH[- ]?[1-4]$') THEN regexp_extract(upper(trim(CHAMBER)), '([1-4])$', 1) ELSE nullif(trim(CHAMBER), '') END AS chamber,
  try_cast(replace(trim(BAGS), ',', '') AS DECIMAL(18,4)) AS bags
FROM stg_ledger
WHERE status IN ('loaded','corrected');
