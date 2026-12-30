# Motor Insurance Claims: SQL Analysis and GLM Pricing (Python + SQLite)

This project prices car insurance the way a general insurer does, using real Australian policy data. It loads 67,856 policies into a SQLite database, checks the data with SQL, analyses claim frequency and cost by risk group, and fits the standard frequency–severity GLMs used in insurance pricing.

**Stack:** Python (pandas, statsmodels, matplotlib) · SQLite / SQL (CTEs, window functions) · pytest

## Data

`dataCar` from the CRAN package **insuranceData** (Wolny-Dominiak & Trzesiok, 2014), originally published with de Jong & Heller (2008), *Generalized Linear Models for Insurance Data*, Cambridge University Press. It contains 67,856 one-year vehicle insurance policies taken out in Australia in 2004 or 2005: vehicle value, body type and age, driver age band, gender, area, exposure (fraction of the year insured), number of claims and total claim cost.

`get_data.py` downloads the file from the CRAN GitHub mirror (`github.com/cran/insuranceData`) and saves `data/dataCar.csv`.

## What it does

1. **SQL data-quality checks** (`sql/quality_checks.sql`): duplicates, exposure outside (0, 1], claim flag vs claim count vs claim cost consistency, negative values, invalid categories. Each check returns a count of failing rows.
2. **SQL analysis** (`sql/analysis.sql`): claim frequency (claims per policy-year), average cost per claim and pure premium by driver age, area and vehicle age; a body-type ranking with `RANK()` and share-of-claims window functions; and claim-cost concentration with `NTILE()`.
3. **Pricing GLMs** (`src/model.py`):
   - Frequency: Poisson GLM on claim counts with a log(exposure) offset.
   - Severity: Gamma GLM (log link) on average cost per claim, weighted by claim count.
   - Pure premium = frequency × severity. Fitted on a random 70% of policies and tested on the other 30%.
4. **Validation**: test-set lift table (actual vs predicted by decile of predicted risk), Poisson deviance vs a no-rating model, and a Gini coefficient.

## Key results

| | |
|---|---|
| Policies / policy-years | 67,856 / 31,801 |
| Claims | 4,937 |
| Claim frequency | 0.155 claims per policy-year |
| Average cost per claim | $1,887 |
| Pure premium (cost per policy-year) | $293 |
| Data-quality checks | all 7 checks pass; 53 policies with a $0 vehicle value flagged |

- **Young drivers cost the most.** The youngest age band has 0.201 claims per policy-year and a $500 pure premium, against 0.125 and $205 for band 5.
- **GLM relativities** (vs a base of driver age band 3): youngest drivers have **1.25×** the claim frequency (95% CI 1.10–1.41) and **1.51×** the cost per claim; age band 5 has 0.75× the frequency; utes have 0.78× the frequency of sedans; area F has 1.62× the cost per claim of area A.
- **Costs are concentrated:** the 5% of claiming policies with the largest costs account for 35% of all claim cost.
- **Out-of-sample:** on the 20,297 test policies the model predicted 1,484 claims against 1,462 actual (+1.5%), and $2.83m of claim cost against $2.71m actual (+4.5%). The highest-risk decile had 1.84× the actual claim frequency of the lowest.
- **Honest limitation:** the rating factors explain little of the policy-level randomness (test Gini 0.089; deviance 0.4% below a no-rating model). That is typical for motor claims with only six rating factors, and it is why real insurers add driving history, postcode and telematics.

Charts: `output/frequency_by_driver_age.png`, `output/driver_age_relativities.png`, `output/lift_chart_test.png`. The full write-up is in `James_Nguyen_Motor_Insurance_Report.pdf`.

## Run it

```bash
pip install -r requirements.txt
python get_data.py      # downloads and converts the data (already included in data/)
python run_all.py       # builds output/policies.db, runs checks, SQL, GLMs and charts
pytest -q               # 7 tests
```

## Tests

`tests/test_pipeline.py` checks that all rows load, the quality checks pass on the real data **and catch planted errors**, SQL frequencies match a pandas calculation, the Poisson GLM reproduces total training claims, the train/test split is reproducible and disjoint, and the deviance function is correct.

## Limitations

- The data is from 2004–05, so claim costs are well below today's levels; the relationships between risk factors are what matter here.
- Driver age and area are given only as bands and letters, so the analysis cannot be more granular.
- The severity model ignores the very large claims' heavy tail; a real pricing review would cap large claims and load for them separately.
- This is a learning project, not a production pricing model.
