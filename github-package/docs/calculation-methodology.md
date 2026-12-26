# How the numbers are calculated

**Every figure is calculated by code. The language model does no arithmetic.** It interprets results, explains what they mean for the business and drafts insights.

## Where each number comes from

| Output | Calculated by |
|---|---|
| Metrics, margins, growth, burn, collections, working capital, concentration | One formula library, `config/metric_definitions.yaml` |
| Custom metrics and edited formulas | The same library, with your version laid over it for the months you chose |
| Runway metric | The formula library |
| Base and downside cash scenarios, fundraising dates | Month-by-month projection in `scripts/forecast_runway.py` |
| Budget variances, targets, achievement | `scripts/monitor_targets.py` |
| Alert levels and deviations | `scripts/evaluate_alerts.py` |
| Quarterly figures | Months added, balances taken at quarter end, percentages weighted by revenue, then the same formula library |
| Numbers inside concerns, questions, reviews and investor updates | Sentence templates filled with the results above |
| Excel calculation workbook | The same formulas translated to live Excel formulas |

The dashboard page has its own copy of this engine in JavaScript, so it works without Claude. Tests run both on the same files and compare every record. They agree.

## What the audit of version 1.5 found

| Finding | Change in 1.6 |
|---|---|
| No calculated figure came from the language model, and none was typed in by hand. The expected answers in "Verify in five minutes" are also computed from the workbook's cells | None needed |
| Claude's own chat commentary could contain a number nobody checked | The Skill now tells Claude to run `check-text` on what it writes. It flags numbers the records do not support. It is a safeguard, not proof: a wrong number that equals another recorded figure can pass |
| "Verified" described data quality, not the calculation | Each result now has a second, separate calculation. The label appears only when both agree |
| Formulas could not differ by company or month | Formula versions, each with a start month, reason and author |

## New formulas and duplicates

Before a new formula is saved, the engine compares it with every existing one: the library, reported lines, and metrics people added for this or other companies. It compares results, not text. Both formulas are worked out in exact fractions on 32 sets of test numbers. Eight sets fill every line, eight fill only what the company reports, eight only what the new formula reads, and eight leave random gaps. The numbers come from a fixed rule, so the same formula always gets the same answer.

- **Already exists:** both give the same result on every test set where each has one. Saving is blocked. A note says if they differ when lines are missing or a value is zero or negative.
- **Already covered:** the existing metric gives the same result from the lines this formula reads, but can also use others. You are asked to check, then may save.
- **Similar:** the same measure on another scale, upside down, or equal only for the lines this company reports, a near-identical name, or the same inputs. You are asked to check, then may save.

This is a strong test, not a mathematical proof. Two different formulas agreeing by chance on every set is extremely unlikely. Two that differ only in a rare case, such as a cap that the test numbers never reach, could be treated as the same.

A description in words is turned into a formula by fixed rules and a list of metric names, without a language model. If any word cannot be placed, no formula is made.

## The second calculation

`scripts/verify_calculations.py` and, in the page, `assets/verify.js` share no code with the engine. They read the reported figures and the formulas themselves, use their own calendar, and work in exact fractions. A result is:

- **Verified:** both calculations agree within one part in a million.
- **Difference:** they do not. Do not use the figure.
- **Not enough data:** both agree that the MIS lacks an input.
- **Not tested:** no separate calculation exists. In the NeuroLens report nothing has this status; a rule that combines several conditions would.

This checks the arithmetic. It cannot tell you that a formula is the right one for a business, or that the MIS itself is correct.

The [sample report](../samples/Calculation%20Audit%20Report.xlsx) covers NeuroLens. It also has a sheet of arithmetic written out by hand from the MIS cells. To make one for your own companies, use **Formula & Audit Centre > Calculation Audit Report**, or ask Claude to audit the calculations. Claude's version also checks the Excel, Word and PDF files.

## Changing a formula

Open any figure, choose **Edit Formula**, and pick a common choice or build one from metrics and operators. The editor compares both results for every month and lists the other metrics that move.

- **Months.** A formula applies from the month you choose. Earlier months keep the earlier formula.
- **Issued reviews stay.** If a month is recalculated, its new review becomes a further revision.
- **Versions are only added.** You can restore any earlier version or the default.
- **What is refused:** wrong units, circular use, unknown metrics, no result for any month, and anything that is not arithmetic. The editor reads formulas itself and never runs code.
- **Who can edit.** You can limit saving to chosen profiles. A profile is picked from a list, not signed in, so this is a guard against mistakes, not security. To stop someone editing, share the page as view only.

Runway choices:

| Choice | Burn used |
|---|---|
| Three-month average (default) | Burn before financing, averaged over up to three months |
| Latest month | The latest month only |
| Six-month average | Up to six months |
| Normalised operating | Three-month average of burn without financing, and without capex and tax where the MIS reports them |
| Forward projected | Average of the next three months, if the average monthly change of the last three continues |

The runway metric and the cash scenarios are separate methods. Editing the metric does not change the scenarios, which use the growth, payment and fundraising assumptions under **Change assumptions**. Editing a figure the scenarios start from, such as gross margin or average burn, does change them.

## The full library

101 formulas. "First available of" means the first item the MIS supports is used. "Unit" and "site" are replaced by your company's own words, such as screening or clinic.

### Revenue

| Metric | Formula | Unit | Assumption |
|---|---|---|---|
| Revenue growth (MoM) | (Revenue ÷ Revenue 1 month earlier − 1) × 100 | % |  |
| Compound monthly growth (3m) | ((Revenue ÷ Revenue 3 months earlier) ^ (1 ÷ 3) − 1) × 100 | % |  |
| Incremental revenue | Revenue − Revenue 1 month earlier | Reporting unit |  |
| Annualised revenue run rate | Revenue × 12 ÷ months in the period | Reporting unit | Assumes the current period repeats for a year. |
| ARR | Monthly recurring revenue × 12 ÷ months in the period | Reporting unit |  |
| Recurring share of revenue | Monthly recurring revenue ÷ Revenue × 100 | % |  |
| Revenue (last twelve months) | 12-month total of Revenue | Reporting unit |  |
| Order book cover | Order book ÷ (Revenue ÷ months in the period) (only if above zero) | Months |  |
| Order book conversion | Revenue ÷ Order book 1 month earlier (only if above zero) × 100 | % |  |

### Profitability

| Metric | Formula | Unit | Assumption |
|---|---|---|---|
| Gross profit | First available of: Revenue − Cost of goods sold; Revenue × Gross margin (reported) ÷ 100; Gross profit (reported) | Reporting unit |  |
| Gross margin | Gross profit ÷ Revenue × 100 | % |  |
| Gross margin change (bps) | (Gross margin − Gross margin 1 month earlier) × 100 | bps |  |
| Gross margin change over 3 months (bps) | (Gross margin − Gross margin 3 months earlier) × 100 | bps |  |
| Cost of goods sold (derived) | Revenue − Gross profit | Reporting unit |  |
| EBITDA (estimated operating result) | First available of: Gross profit − Operating expenses excl. COGS; EBITDA (reported) | Reporting unit | Equals EBITDA only if operating expenses exclude depreciation, interest and tax. |
| EBITDA margin | EBITDA (estimated operating result) ÷ Revenue × 100 | % |  |
| EBIT | First available of: EBITDA (estimated operating result) − Depreciation and amortisation; EBIT (reported) | Reporting unit |  |
| EBIT margin | EBIT ÷ Revenue × 100 | % |  |
| PAT margin | Profit after tax ÷ Revenue × 100 | % |  |
| Contribution | Gross profit − (first available of: Logistics cost + Other variable costs (0 if not reported); Other variable costs) | Reporting unit |  |
| Contribution margin | Contribution ÷ Revenue × 100 | % |  |
| Operating break-even revenue | Operating expenses excl. COGS ÷ Gross margin (only if above zero) × 100 | Reporting unit |  |

### Operating expenses

| Metric | Formula | Unit | Assumption |
|---|---|---|---|
| Operating expenses excl. COGS | First available of: Operating expenses excl. COGS; Total expenses − Cost of goods sold | Reporting unit |  |
| Operating expense growth | (Operating expenses excl. COGS ÷ Operating expenses excl. COGS 1 month earlier − 1) × 100 | % |  |
| Opex to revenue | Operating expenses excl. COGS ÷ Revenue × 100 | % |  |
| Employee cost to revenue | Employee cost ÷ Revenue × 100 | % |  |
| R&D intensity | R&D expense ÷ Revenue × 100 | % |  |
| Sales and marketing to revenue | Sales and marketing expense ÷ Revenue × 100 | % |  |

### Operating leverage

| Metric | Formula | Unit | Assumption |
|---|---|---|---|
| Gross profit cover of opex | Gross profit ÷ Operating expenses excl. COGS × 100 | % |  |
| Incremental gross profit | Gross profit − Gross profit 1 month earlier | Reporting unit |  |
| Incremental operating expenses | Operating expenses excl. COGS − Operating expenses excl. COGS 1 month earlier | Reporting unit |  |
| Incremental gross profit per unit of incremental opex | Incremental gross profit ÷ Incremental operating expenses (only if above zero) | Times |  |
| Incremental gross profit per unit of incremental opex (3m) | (Gross profit − Gross profit 3 months earlier) ÷ (Operating expenses excl. COGS − Operating expenses excl. COGS 3 months earlier) (only if above zero) | Times |  |
| Incremental EBITDA margin | (EBITDA (estimated operating result) − EBITDA (estimated operating result) 1 month earlier) ÷ Incremental revenue (only if above zero) × 100 | % |  |
| Expense elasticity | (Operating expenses excl. COGS ÷ Operating expenses excl. COGS 1 month earlier − 1) × 100 ÷ Revenue growth (MoM) (only if above zero) | Times |  |

### Cash flow

| Metric | Formula | Unit | Assumption |
|---|---|---|---|
| Net cash burn | Cash balance 1 month earlier − Cash balance | Reporting unit |  |
| Net financing inflow | First available of: Equity raised + Debt drawn (0 if not reported) − Debt repaid (0 if not reported); Debt drawn − Debt repaid (0 if not reported); 0 − Debt repaid | Reporting unit |  |
| Cash burn before financing | Net cash burn + Net financing inflow (0 if not reported) | Reporting unit | Equals net cash burn when the MIS reports no financing flows. |
| Operating burn | Cash burn before financing − Capital expenditure (0 if not reported) − Tax paid (0 if not reported) | Reporting unit | Capex, tax and financing are removed only where the MIS reports them. |
| Average monthly burn (3m) | 3-month average of Cash burn before financing | Reporting unit | Uses fewer months when history is shorter. |
| Burn against prior 3m average | (Cash burn before financing ÷ average of Cash burn before financing over the previous 3 months (only if above zero) − 1) × 100 | % |  |
| Gross cash outflow | Collections + Cash burn before financing | Reporting unit |  |
| Operating cash flow (estimated) | First available of: Operating cash flow (reported); EBITDA (estimated operating result) − (Receivables − Receivables 1 month earlier) − (Inventory − Inventory 1 month earlier) (0 if not reported) + (Payables − Payables 1 month earlier) (0 if not reported) | Reporting unit |  |
| Free cash flow (estimated) | Operating cash flow (estimated) − Capital expenditure (0 if not reported) − Tax paid (0 if not reported) | Reporting unit |  |
| Unexplained cash movement | 0 − Cash burn before financing − Free cash flow (estimated) | Reporting unit |  |
| Burn to revenue | Cash burn before financing (only if above zero) ÷ Revenue | Times |  |
| Burn to gross profit | Cash burn before financing (only if above zero) ÷ Gross profit (only if above zero) | Times |  |

### Cash collections

| Metric | Formula | Unit | Assumption |
|---|---|---|---|
| Collections | First available of: Collections (reported); Receivables 1 month earlier + (first available of: Credit sales; Revenue) − Receivables | Reporting unit | Where credit sales are not reported total revenue is the proxy. Write-offs and customer advances would distort the estimate. |
| Collections to revenue | Collections ÷ Revenue × 100 | % |  |
| Collection efficiency | Collections ÷ (Receivables 1 month earlier + (first available of: Credit sales; Revenue)) (only if above zero) × 100 | % |  |
| Overdue share of receivables | Overdue receivables ÷ Receivables × 100 | % |  |

### Working capital

| Metric | Formula | Unit | Assumption |
|---|---|---|---|
| Receivable days | Receivables ÷ (first available of: Credit sales; Revenue) × days in the month | Days | Uses revenue as a proxy for credit sales when credit sales are not reported. |
| Receivable days (3m sales basis) | Receivables ÷ 3-month total of Revenue × days in the 3 months | Days |  |
| Receivables growth less revenue growth | (Receivables ÷ Receivables 1 month earlier − 1) × 100 − ((Revenue ÷ Revenue 1 month earlier − 1) × 100) | Points |  |
| Payable days | Payables ÷ Cost of goods sold (derived) (only if above zero) × days in the month | Days |  |
| Inventory days | Inventory ÷ Cost of goods sold (derived) (only if above zero) × days in the month | Days |  |
| Inventory turns (annualised) | Cost of goods sold (derived) × 12 ÷ months in the period ÷ Inventory | Times |  |
| Cash conversion cycle | Receivable days + Inventory days − Payable days | Days |  |
| Trade working capital | Receivables + Inventory − Payables | Reporting unit |  |

### Liquidity

| Metric | Formula | Unit | Assumption |
|---|---|---|---|
| Available cash | Cash balance − Restricted cash (0 if not reported) | Reporting unit | Assumes all cash is unrestricted unless restricted cash is reported. |
| Cash runway (3m average burn) | Available cash ÷ Average monthly burn (3m) (only if above zero) | Months |  |
| Cash runway (latest month burn) | Available cash ÷ Cash burn before financing (only if above zero) | Months |  |
| Current ratio | Current assets ÷ Current liabilities | Times |  |
| Quick ratio | (Current assets − Inventory (0 if not reported)) ÷ Current liabilities | Times |  |

### Capital efficiency

| Metric | Formula | Unit | Assumption |
|---|---|---|---|
| Burn multiple (3m) | 3-month total of Cash burn before financing ÷ ((Revenue − Revenue 3 months earlier) × 12) (only if above zero) | Times | Uses annualised revenue as a proxy for net new ARR. |
| ROCE (annualised) | EBIT × 12 ÷ months in the period ÷ (Shareholders' equity + Total debt (0 if not reported)) (only if above zero) × 100 | % |  |
| ROIC (annualised) | EBIT × 12 ÷ months in the period ÷ (Shareholders' equity + Total debt (0 if not reported) − Cash balance) (only if above zero) × 100 | % | Pre-tax because the effective tax rate is not normally in an MIS. |
| ROE (annualised) | Profit after tax × 12 ÷ months in the period ÷ Shareholders' equity (only if above zero) × 100 | % |  |
| Asset turnover (annualised) | Revenue × 12 ÷ months in the period ÷ Total assets | Times |  |
| Capital intensity | Capital expenditure ÷ Revenue × 100 | % |  |

### Leverage

| Metric | Formula | Unit | Assumption |
|---|---|---|---|
| Net debt | Total debt − Cash balance | Reporting unit |  |
| Debt to equity | Total debt ÷ Shareholders' equity (only if above zero) | Times |  |
| Interest coverage | EBIT ÷ Interest expense (only if above zero) | Times |  |
| DSCR | EBITDA (estimated operating result) ÷ (Interest expense + Debt repaid (0 if not reported)) (only if above zero) | Times |  |

### Customer concentration

| Metric | Formula | Unit | Assumption |
|---|---|---|---|
| Largest customer revenue | Revenue × Largest customer, % of revenue ÷ 100 | Reporting unit |  |
| Revenue excluding largest customer | Revenue − Largest customer revenue | Reporting unit | The largest customer may not be the same entity in every period. |
| Growth excluding largest customer | (Revenue excluding largest customer ÷ Revenue excluding largest customer 1 month earlier − 1) × 100 | % |  |
| Largest customer share of incremental revenue | (Largest customer revenue − Largest customer revenue 1 month earlier) ÷ Incremental revenue (only if above zero) × 100 | % |  |

### Productivity

| Metric | Formula | Unit | Assumption |
|---|---|---|---|
| Volume per site | Activity volume ÷ Operating sites | Number | Month-end site count is a proxy for average active sites. |
| Revenue per site | Revenue ÷ Operating sites | Reporting unit | Month-end site count is a proxy for average active sites. |
| Gross profit per site | Gross profit ÷ Operating sites | Reporting unit | Month-end site count is a proxy for average active sites. |
| Incremental revenue per added site | Incremental revenue ÷ (Operating sites − Operating sites 1 month earlier) (only if above zero) | Reporting unit |  |
| Revenue per customer | Revenue ÷ Customers | Reporting unit |  |
| Revenue per employee | Revenue ÷ Employees | Reporting unit |  |

### Unit economics

| Metric | Formula | Unit | Assumption |
|---|---|---|---|
| Blended revenue per unit | Revenue × currency units ÷ Activity volume | Whole currency | Blended: includes any lease, subscription or other income not charged per unit. |
| COGS per unit | Cost of goods sold (derived) × currency units ÷ Activity volume | Whole currency |  |
| Gross profit per unit | Gross profit × currency units ÷ Activity volume | Whole currency |  |
| Operating expense per unit | Operating expenses excl. COGS × currency units ÷ Activity volume | Whole currency |  |
| EBITDA per unit | EBITDA (estimated operating result) × currency units ÷ Activity volume | Whole currency |  |
| Cash burn per unit | Cash burn before financing (only if above zero) × currency units ÷ Activity volume | Whole currency |  |

### Earnings quality

| Metric | Formula | Unit | Assumption |
|---|---|---|---|
| Cash conversion | Operating cash flow (estimated) ÷ EBITDA (estimated operating result) (only if above zero) × 100 | % |  |
| Other income to PAT | Other income ÷ Profit after tax (only if above zero) × 100 | % |  |

### Sector operations

| Metric | Formula | Unit | Assumption |
|---|---|---|---|
| Capacity utilisation | First available of: Activity volume ÷ Installed capacity × 100; Capacity utilisation (reported) | % |  |
| Scrap rate | Scrap or waste ÷ (Activity volume + Scrap or waste) (only if above zero) × 100 | % |  |
| Material yield | Activity volume ÷ Raw material consumed × 100 | % |  |
| Output per machine hour | Activity volume ÷ Machine hours | Number |  |
| Take rate | Revenue ÷ GMV × 100 | % |  |
| Customer acquisition cost | Sales and marketing expense ÷ New customers (only if above zero) | Reporting unit |  |
| CAC payback | Customer acquisition cost ÷ (Gross profit ÷ months in the period ÷ Customers) (only if above zero) | Months |  |
| LTV to CAC | Gross profit ÷ months in the period ÷ Customers ÷ (Customer churn (only if above zero) ÷ 100) ÷ Customer acquisition cost | Times | Assumes the churn reported is monthly. |
| Credit cost (annualised) | Credit cost × 12 ÷ months in the period ÷ Assets under management × 100 | % |  |
