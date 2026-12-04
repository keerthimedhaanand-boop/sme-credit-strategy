-- Realised economics on matured loans (issued Jun 2007 - Jun 2014, every outcome known), small business vs consumer, by grade.
SELECT segment, grade,
       COUNT(*)                                    AS loans,
       SUM(funded_amnt)                            AS lent,
       AVG(int_rate)                               AS avg_apr,
       AVG(CAST(defaulted AS INT))                 AS bad_rate,
       SUM(net_loss) / SUM(funded_amnt)            AS net_loss_rate,
       100 * SUM(cash_profit) / SUM(funded_amnt)   AS return_per_100
FROM loans
WHERE resolved AND issue_d <= DATE '2014-06-01'
GROUP BY segment, grade
ORDER BY segment, grade;
