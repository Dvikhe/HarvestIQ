-- Define price gap and payment delay once for each accepted transaction.
-- Requires fact_transaction and a unique fact_market_daily row per market, variety and date.
CREATE OR REPLACE VIEW v_transaction_measures AS
WITH matched AS (
  SELECT t.*,
    CASE WHEN t.transaction_type = 'purchase' THEN 'Agra'
         WHEN t.transaction_type = 'sale' AND lower(trim(t.market)) = 'direct' THEN 'Agra'
         ELSE trim(t.market) END AS reference_market,
    m.min_price_per_qtl, m.modal_price_per_qtl, m.max_price_per_qtl
  FROM fact_transaction AS t
  LEFT JOIN fact_market_daily AS m
    ON lower(trim(m.market)) = lower(trim(CASE
         WHEN t.transaction_type = 'purchase' THEN 'Agra'
         WHEN t.transaction_type = 'sale' AND lower(trim(t.market)) = 'direct' THEN 'Agra'
         ELSE t.market END))
   AND lower(trim(m.variety)) = lower(trim(t.variety))
   AND m.market_date = t.transaction_date
), priced AS (
  SELECT *,
    CASE lower(trim(grade))
      WHEN 'gulla' THEN max_price_per_qtl
      WHEN 'medium' THEN modal_price_per_qtl
      WHEN 'kirri' THEN min_price_per_qtl
      ELSE NULL END AS reference_price_per_qtl
  FROM matched
)
SELECT *,
  CASE WHEN rate_per_qtl IS NOT NULL AND reference_price_per_qtl IS NOT NULL
       THEN rate_per_qtl - reference_price_per_qtl ELSE NULL END AS price_gap_per_qtl,
  CASE WHEN payment_date >= transaction_date
       THEN date_diff('day', transaction_date, payment_date) ELSE NULL END AS payment_delay_days
FROM priced;
