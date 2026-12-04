# sme-credit-strategy

**Are small-business loans priced and forecast correctly? A credit strategy analysis of 247,000 matured LendingClub
loans, plus a backtested loss-rate forecast for the 2015–2016 vintages still running.**

Built to answer the questions an SME lender's credit strategy team works on: which segments lose more than the price
covers, how fast losses on new lending will build up, and what to change.

## Key findings

1. **Small-business loans lost 2.2x as much as consumer loans** (13.7% vs 6.3% of $ lent) but were priced only
   1.8 points higher (14.6% vs 12.8% average APR), so they returned **$5.09 per $100 lent vs $10.25**.
2. **The gap holds at every grade.** Grade A small-business loans lost 7.7% vs 2.4% for grade A consumer loans at the
   same 7.5–7.6% APR. A consumer-built grade does not rank SME risk on its own.
3. **Recommendation:** an SME-specific pricing add-on of roughly 2.4–5.6 APR points for grades A–E would bring SME
   returns in line with consumer loans of the same grade; SME grade G was the only loss-making cell and should be
   declined.
4. **Loss forecasting:** a chain-ladder forecast built on all history under-forecast 36-month losses by 14%.
   Using only the most recent matured vintages cut the error to **4.9%** (backtest on eight 2012–2013 vintages,
   forecasting from month 12).
5. **Early warning:** the live forecast puts the 2016 vintages at 13.1–15.9% lifetime default vs 12.2% for the
   2013–2014 benchmark, with 2016-Q3 running about 30% worse, a signal to tighten before losses show up in full.

![SME vs consumer](outputs/sme_vs_consumer.png)
![Loss forecast](outputs/loss_forecast.png)

## Results tables

| Segment (matured loans, issued Jun 2007 – Jun 2014) | Loans | Avg APR | Net loss rate | Return per $100 |
|---|---|---|---|---|
| Consumer | 243,113 | 12.8% | 6.3% | $10.25 |
| Small business | 4,266 | 14.6% | 13.7% | $5.09 |

| Forecast backtest (month 12 → month 36) | Mean abs. error | Bias |
|---|---|---|
| Development factors from all history (2009–2011) | 14.1% | −14.1% (too low) |
| Development factors from recent vintages only (2011) | **4.9%** | +1.9% |

Grade-level detail: [`outputs/segment_economics.csv`](outputs/segment_economics.csv); live forecast by vintage:
[`outputs/loss_forecast_live.csv`](outputs/loss_forecast_live.csv); all numbers: [`outputs/results.json`](outputs/results.json).

## How it works

| File | What it does |
|---|---|
| `sql/01_loans.sql` | One row per 36-month loan: segment, vintage, default month, net loss (principal lost after recoveries), cash profit |
| `sql/02_vintage_curves.sql` | Cumulative default rate by vintage and month on book (only where every loan is old enough) |
| `sql/03_segment_economics.sql` | Loss rate, APR and realised return by segment and grade on matured loans |
| `run_analysis.py` | Runs the SQL in DuckDB, the chain-ladder backtest and live forecast, and draws the charts |

```bash
pip install -r requirements.txt
bash scripts/get_data.sh                 # downloads and converts the public LendingClub data
python run_analysis.py data/lc_all.parquet
```

## Method notes and limitations

* "Small business" = LendingClub loans with purpose `small_business` (personal loans used for a business), the closest
  public proxy for SME lending; true SME lenders also use business accounts, turnover and sector data.
* The SME sample is small at the extremes (53 grade G loans), so the G result is directional.
* The APR add-on is approximate: the return gap is spread over an average loan life of about 1.5 years.
* Default month is approximated by the last payment month; the newest vintages still have loans in arrears that have
  not yet charged off, so their actuals are understated.
* US data in dollars, not a UK SME book.

Related projects: [credit-strategy-npv](https://github.com/keerthimedhaanand-boop/credit-strategy-npv) (PD model,
cohort NPV, cut-off and pricing) and [lending-portfolio-monitor](https://github.com/keerthimedhaanand-boop/lending-portfolio-monitor)
(SQL vintage, arrears and actual-vs-expected monitoring).

*Author: Keerthi Medha Anand, MSc Advanced Data Science & AI, University of Liverpool*
