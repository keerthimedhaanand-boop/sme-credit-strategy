"""SME credit strategy: are small-business loans priced and forecast correctly?

1. Segment economics: small-business vs consumer loans at the same grade.
2. Loss forecasting: chain-ladder on vintage curves, backtested, with a recency-weighted fix.
3. A live 36-month loss forecast for open vintages.

Usage:  python run_analysis.py data/lc_all.parquet
"""
import json, sys
from pathlib import Path
import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).parent; OUT = ROOT / "outputs"; OUT.mkdir(exist_ok=True)
con = duckdb.connect()
con.execute("SET VARIABLE src = ?", [sys.argv[1] if len(sys.argv) > 1 else "data/lc_all.parquet"])
for f in ["01_loans.sql", "02_vintage_curves.sql"]:
    con.execute((ROOT / "sql" / f).read_text())
res = {}

# ------------------------------------------------------------ 1. segment economics
seg = con.execute((ROOT / "sql" / "03_segment_economics.sql").read_text()).df()
seg.to_csv(OUT / "segment_economics.csv", index=False)
tot = con.execute("""SELECT segment, COUNT(*) n, SUM(net_loss)/SUM(funded_amnt) loss, AVG(int_rate) apr,
                            100*SUM(cash_profit)/SUM(funded_amnt) ret
                     FROM loans WHERE resolved AND issue_d <= DATE '2014-06-01' GROUP BY segment""").df().set_index("segment")
res["segment_totals"] = tot.round(4).to_dict(orient="index")
p = seg.pivot(index="grade", columns="segment")
fig, ax = plt.subplots(1, 2, figsize=(12, 4))
x = np.arange(len(p)); w = 0.38
for i, (col, lab) in enumerate([("net_loss_rate", "Net loss, % of $ lent"), ("return_per_100", "Realised return per $100 lent")]):
    k = 100 if col == "net_loss_rate" else 1
    ax[i].bar(x - w/2, p[(col, "Consumer")] * k, w, label="Consumer")
    ax[i].bar(x + w/2, p[(col, "Small business")] * k, w, label="Small business")
    ax[i].set_xticks(x, p.index); ax[i].set_ylabel(lab); ax[i].legend(); ax[i].axhline(0, color="k", lw=0.6)
ax[0].set_title("Same grade, same price, much higher losses for SMEs")
ax[1].set_title("SME loans earn far less at every grade A-E")
plt.tight_layout(); plt.savefig(OUT / "sme_vs_consumer.png", dpi=130); plt.close()

# SME APR uplift needed to match consumer return at the same grade (approx: return gap spread over avg 1.5-yr life)
gap = (p[("return_per_100", "Consumer")] - p[("return_per_100", "Small business")]) / 1.5
res["sme_apr_uplift_pts"] = gap.round(2).to_dict()

# ------------------------------------------------------------ 2. chain-ladder loss forecasting with backtest
tri = con.execute("SELECT * FROM vintage_curves").df().pivot(index="vintage", columns="mob", values="cum_default_rate").sort_index()
mobs = list(tri.columns)
def factors(rows):
    f = {}
    for a, b in zip(mobs[:-1], mobs[1:]):
        x = rows[[a, b]].dropna(); x = x[x[a] > 0]
        f[b] = x[b].sum() / x[a].sum()
    return f
def project(row, f):
    last = row.last_valid_index(); v = row[last]
    for m in mobs:
        if last < m <= 36: v *= f[m]
    return v

test = tri[(tri.index >= "2012") & (tri.index < "2014")]
bt = {}
for label, lo in [("all history (2009-11)", "2009"), ("recent only (2011)", "2011")]:
    f = factors(tri[(tri.index >= lo) & (tri.index < "2012")])
    err = pd.Series({v: project(test.loc[v, :12], f) / test.loc[v, 36] - 1 for v in test.index})
    bt[label] = {"MAPE": round(err.abs().mean(), 4), "bias": round(err.mean(), 4)}
res["backtest_forecast_from_month12_to_month36"] = bt

# live forecast: development factors from the most recent fully matured vintages (2013-2014)
f_live = factors(tri[(tri.index >= "2013") & (tri.index < "2015")])
live = tri[tri.index >= "2015"]
fc = pd.DataFrame({"months_observed": [live.loc[v].last_valid_index() for v in live.index],
                   "defaulted_so_far": [live.loc[v].dropna().iloc[-1] for v in live.index],
                   "forecast_36m": [project(live.loc[v], f_live) for v in live.index]}, index=live.index)
fc = fc[fc.months_observed >= 9]
fc.round(4).to_csv(OUT / "loss_forecast_live.csv")
res["live_forecast"] = fc.round(4).to_dict(orient="index")
res["benchmark_2013_2014_actual_36m"] = round(tri.loc[(tri.index >= "2013") & (tri.index < "2015"), 36].mean(), 4)

fig, ax = plt.subplots(figsize=(8, 4))
for v in ["2013-Q1", "2014-Q1", "2015-Q1", "2015-Q3", "2016-Q1", "2016-Q3"]:
    obs = tri.loc[v].dropna(); last = obs.index[-1]
    ax.plot(obs.index, obs * 100, marker=".", label=v)
    if last < 36:
        ms = [last] + [m for m in mobs if last < m <= 36]; vals = [obs.iloc[-1]]
        for m in ms[1:]: vals.append(vals[-1] * f_live[m])
        ax.plot(ms, np.array(vals) * 100, "--", color=ax.lines[-1].get_color())
ax.set(title="Cumulative default rate by vintage: actual (solid), forecast (dashed)",
       xlabel="Months on book", ylabel="% of $ lent defaulted"); ax.legend(fontsize=8, ncol=2)
plt.tight_layout(); plt.savefig(OUT / "loss_forecast.png", dpi=130); plt.close()

json.dump(res, open(OUT / "results.json", "w"), indent=2, default=float)
print(json.dumps(res, indent=2, default=float)); print(seg.round(4).to_string())
