# Loans data and reproduction

From the repository root, run `python -m loans.data.generate` to write
`loans/data/out/data.sqlite`. Run `python -m pytest tests/l-data/test_generator.py -q -s`
for an independent build in a temporary directory. On the event laptop, set
`$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'` first. The database tables are
applicants (JSON), rows (observed features and true outcome) and labels
(one per error). Only the last table contains error labels.

## What is measured

India's [PLFS April–June 2024, Statement 3](https://mospi.gov.in/sites/default/files/publication_reports/Quarterly_Bulletin_PLFS_April_June_2024.pdf#page=7)
gives 49% regular wage/salaried, 40% self-employed and 11% casual labour among
urban workers aged 15+ in current weekly status. We use the proportions as
sampling weights. The last share is an approximation for the gig category.
Within the self-employed share, after the required home-based draws we
allocate 70% of the remainder to shop-based and 30% to MSME owner.

[PLFS 2023–24, Statements 10 and 12](https://www.mospi.gov.in/sites/default/files/publication_reports/AnnualReport_PLFS2023-24L2.pdf#page=47)
give April–June urban monthly earnings of INR 24,434 for regular salaried
workers and INR 20,413 gross for self-employment (both sexes combined).
These set pre-clipping lognormal means. The latter also proxies gig work.
These are worker aggregates. Loan applicants may have a different distribution.

## What is simulated

All applicants, credit records, outcomes and errors are synthetic. The income
log standard deviation of 0.55, clipped limits, gender mix, occupation mapping,
credit, statement and loan distributions are assumptions. Thin means under
12 months of history. Credit stress and past delinquency share a normal shock
with coefficient 0.35. DPD bucket probabilities are 78/12/5/3.5/1.5 percent.
The true logit uses Blueprint §3 with independent Gaussian noise (SD 0.2).
Only the intercept is solved for 8% expected events. The observed bureau
is edited after calculating each true risk. No fitted model or score is used.

All three error cohorts are disjoint draws from current payers. The 1% open
after closure and 1% card balance rates are illustrative assumptions.
Labels identify the primary field. To restore a closure, also restore the
closing month from the statement and set outstanding and EMI to zero.
For stale DPD clear late_month too. The 70% match and zero match among
genuine externally serviced late payments make evidence precision high
by construction. Do not generalize detection performance to customer data.

## Independent real-data experiment

See `benchmark.py` for download and offline run instructions. The [UCI
dataset](https://doi.org/10.24432/C55S3H) measures Taiwanese card defaults.
Its 19 selected credit variables have different meanings from the 19 Loans
inputs. It is used only in the standalone experiment. Neither data nor a
trained model from this experiment enters any demo path.
