-- Cumulative default rate (% of $ lent) by vintage and months on book, only where every loan is old enough.
CREATE OR REPLACE TABLE vintage_curves AS
WITH mobs AS (SELECT range AS mob FROM range(3, 37, 3)),
v AS (SELECT vintage, MIN(months_on_book) min_age, SUM(funded_amnt) lent FROM loans GROUP BY vintage)
SELECT v.vintage, m.mob,
       SUM(CASE WHEN l.default_mob <= m.mob THEN l.funded_amnt ELSE 0 END) / v.lent AS cum_default_rate
FROM v JOIN mobs m ON m.mob <= v.min_age
JOIN loans l ON l.vintage = v.vintage
GROUP BY v.vintage, m.mob, v.lent;
