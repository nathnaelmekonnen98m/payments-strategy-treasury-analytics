# Payments strategy & treasury analytics

**Nathnael Mekonnen · Independent portfolio case · Python, SQL and Excel**

Should a payments platform cut its fee from 2.9% to 2.6%? **Keep standard pricing and test a targeted discount.** A 20% increase in payment volume would raise revenue by 7.6% but lower gross profit by 16.1%. The simulation estimates the hurdle a pilot must clear. It cannot predict how merchants will respond.

[Six-slide decision brief](reports/Decision.pdf) · [Editable financial model](reports/Model.xlsx) · [Monthly KPIs](reports/monthly.csv) · [Exception report](reports/review.csv)

![Daily treasury dashboard](reports/dashboard.png)

All records are synthetic. The company, pricing assumptions and payout terms are fictional. No employer data or proprietary payment records are used. This case was developed with AI assistance.

## Economics of a fee cut

The 2025 simulation produced 152,206 attempts, 146,824 successful payments, $17.47 million in captured volume and $174,330 in gross profit. Success is measured by count. Fee revenue and volume are measured before refunds.

| Decision test | Calculation | Required additional volume |
|---|---|---:|
| Preserve fee revenue | 2.9% / 2.6% − 1 | 11.54% |
| Preserve gross profit | (2.9% − c) / (2.6% − c) − 1 | 43.00% |

Here **c** is the 1.8% processing rate plus historical platform dispute losses as a share of captured volume, about 1.9023% combined. A $100 payment contributes approximately $1.00 before the cut and $0.70 after. Fixed costs do not enter the gross profit test. If the new fee is at or below variable cost, volume cannot restore positive gross profit.

**Pilot design.** Randomize eligible merchants within baseline volume bands. Track eight weeks of gross profit per assigned merchant including inactive merchants. Compare changes with the control group, assess uncertainty and monitor churn, disputes and payout delays. Size the experiment using observed merchant variance before launch. Recalculate the hurdle if cost mix shifts.

## Forecasts and treasury

Download the workbook and change blue cells on Inputs or Pricing. To try Google Sheets, import the XLSX and check that Pricing C7 is about 43% before editing. Monthly and Weekly recalculate separately. The Treasury tab is historical. The PDF and dashboard are snapshots of the default assumptions.

| Scenario | Monthly volume growth | Fee | Monthly operating expense | Week 13 cash | Month 12 cash |
|---|---:|---:|---:|---:|---:|
| Downside | −3% | 2.6% | $12,500 | $97,320 | $54,074 |
| Base | 2% | 2.9% | $11,000 | $123,905 | $198,167 |
| Upside | 5% | 2.9% | $11,000 | $126,261 | $247,300 |

Downside also adds 10 basis points to variable costs. Forecasts apply compound growth to December volume. Weekly values use 84/365 of a normalized month and fractional growth periods. Cash gross profit carries two unsettled days into each period, starting with the actual final two simulated days. Each forecast starts with unrestricted cash of $106,220. Both assume uniform within-period sales, no taxes, capital spending, interest or financing. Weekly and monthly periods have different boundaries.

**Daily ledger.** Start with $65,000 of operating cash, zero merchant balances and $132,000 annual operating expense spread evenly. A capture on day T generates net receipts on T+2 and a merchant payout on T+3, including weekends. Unpaid year-end balances remain pending. Merchant funds never enter forecast operating cash.

- Net receipts = gross − refunds − disputes − processing costs.
- Merchant claim = gross − fees − refunds − disputes + platform loss.
- Platform gross profit = fees − processing costs − platform loss.
- Pending = cumulative claims less payouts. Merchant cash is the settled portion awaiting payout.
- Coverage = (own cash + merchant cash) / next payout, blank when no payout is due. This is an internal ratio.
- Stress gap = max(0, next payout + $40,000 operating floor − own cash). Each test assumes the prefunded merchant balance is delayed past payout and no substitute funds arrive.

The worst independent shock needs $25,572 on February 11. A $26,000 contingency line would cover this sample with little headroom. Validate consecutive delays and peak-season growth before choosing a real facility. The 231 positive stress gaps represent hypothetical exposures, not actual failed payouts.

## Reproduce

Use Python 3.12 from the repository root. No credentials or network calls are required after dependency installation.

~~~bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python build.py
python verify.py
~~~

On Windows activate with .venv\Scripts\activate. The build overwrites reports and synthetic data. Save edits separately. The workbook includes Python-calculated result caches. To check an independently recalculated copy, run python verify.py followed by its file path. Narrative conclusions in this README and the slide headlines describe the default run. Review them after changing assumptions.

| File | Purpose |
|---|---|
| [build.py](build.py) | Seeded simulation, SQLite execution, ledger, anomaly review and workbook |
| [metrics.sql](metrics.sql) | Daily aggregates and monthly KPIs including prior-month active merchant retention |
| [forecast.py](forecast.py) | Numeric forecast engine |
| [visuals.py](visuals.py) | Dashboard and six-page presentation rendering, called by build.py |
| [verify.py](verify.py) | Reconciliation and regression checks |
| [payments.csv.gz](data/payments.csv.gz) | One row per attempt, compressed CSV |
| [daily.csv](reports/daily.csv) | Daily ledger and exception commentary in USD |

### Data and model limitations

Seed 2027 generates a growing daily attempt count with a weekend uplift and a rotating pool of merchant IDs. attempt_id is unique, day is the attempt date, merchant is a synthetic identifier and ok is a binary capture flag. gross, fee, cost, refund, dispute and loss are integer cents. Failed attempts have zero amounts. Refunds and disputes are mutually exclusive and attributed to the original day. The platform absorbs 25% of disputed principal and retains processing fees. Negative merchant adjustments are netted across the pool. Individual merchant defaults and settlement calendars are outside scope.

An Isolation Forest trained on January through June scores the second half using volume, success rate, gross profit and disputed volume share. The 4% contamination parameter calibrates a training threshold. **17 days** were flagged, including the injected September 3 success-rate drop. A deterministic text template reports the largest absolute standardized deviation from the previous 28 days. This points reviewers to an unusual metric without claiming causality. Growth and weekends can trigger false positives. A production version would adjust for seasonality and validate alerts against labeled incidents.
