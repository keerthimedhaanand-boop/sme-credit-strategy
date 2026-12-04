-- One row per 36-month loan with vintage, segment and outcome fields. Snapshot = Nov 2017.
CREATE OR REPLACE TABLE loans AS
SELECT
    id, grade, purpose, funded_amnt, int_rate, issue_d, dti,
    CASE WHEN purpose = 'small_business' THEN 'Small business' ELSE 'Consumer' END              AS segment,
    strftime(issue_d, '%Y') || '-Q' || CAST(quarter(issue_d) AS VARCHAR)                       AS vintage,
    date_diff('month', issue_d, DATE '2017-11-01')                                             AS months_on_book,
    (loan_status LIKE '%Charged Off%' OR loan_status = 'Default')                              AS defaulted,
    (loan_status LIKE '%Fully Paid%' OR loan_status LIKE '%Charged Off%' OR loan_status = 'Default') AS resolved,
    CASE WHEN loan_status LIKE '%Charged Off%' OR loan_status = 'Default'
         THEN greatest(1, date_diff('month', issue_d, coalesce(last_pymnt_d, issue_d))) END     AS default_mob,
    CASE WHEN loan_status LIKE '%Charged Off%' OR loan_status = 'Default'
         THEN greatest(0, funded_amnt - total_rec_prncp - (recoveries - collection_recovery_fee)) ELSE 0 END AS net_loss,
    total_pymnt - collection_recovery_fee - funded_amnt                                        AS cash_profit
FROM read_parquet(getvariable('src'))
WHERE term = 36 AND loan_status <> 'Issued';
