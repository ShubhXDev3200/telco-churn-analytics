# Telco customer churn analysis

**Month-to-month fiber customers paying by electronic check accounted for 49.08% of the monthly charges lost to churn.** In this IBM sample, 789 of the segment's 1,307 customers left (60.37%), compared with 26.54% across all customers. The 518 who stayed represent $45,666.60 in monthly charges. Start with a controlled retention pilot for these customers.

[**View live dashboard**](https://shubhxdev3200.github.io/telco-churn-analytics/)

![Overview dashboard showing customer churn and the monthly revenue split](docs/images/overview.png)

## Business questions

The retention team needs to decide which customers to contact first and how much recurring revenue those accounts represent. Each refresh answers the same four questions from the latest customer snapshot.

| Question | Answer from the sample |
| --- | --- |
| How bad is churn? | 1,869 of 7,043 customers churned (26.54%). Their monthly charges totaled $139,130.85. |
| Who is churning? | Within their respective breakdowns, month-to-month contracts (42.71%), tenure of 0–12 months (47.44%), electronic checks (45.29%), and fiber optic service (41.89%) had the highest churn rates. A customer can appear in all four breakdowns. |
| Where is the money at risk? | Retained month-to-month customers with fiber, electronic check, or both represent $100,447.45 per month across 1,304 accounts. The group with both features has the largest exposure at $45,666.60. |
| What should the company do first? | Pilot a voluntary one-year contract offer with the 518 retained accounts in that group. Randomly assign a holdout and compare retention and monthly charges retained after offer costs before expanding. |

The source is one customer snapshot with a churn flag and a monthly charge. Churn rate means the share flagged as churned in that snapshot. Lost monthly revenue sums the monthly charges of those customers. Exposure sums the charges of retained customers meeting the targeting rule. These figures describe the sample. Measuring a trend or the effect of an offer requires new observations.

## Rebuild with Docker

Run the commands from the project root with Docker running. The supplied workspace already contains `data/raw/telco_churn.csv`. For a fresh checkout, download the sample once if it is missing. The raw folder is Git-ignored. [IBM source CSV](https://github.com/IBM/telco-customer-churn-on-icp4d/blob/master/data/Telco-Customer-Churn.csv)

```powershell
if (!(Test-Path data/raw/telco_churn.csv)) {
    New-Item -ItemType Directory -Force data/raw | Out-Null
    Invoke-WebRequest 'https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/master/data/Telco-Customer-Churn.csv' -OutFile data/raw/telco_churn.csv
}
```

**One command rebuilds the warehouse, runs the dbt tests, generates documentation, exports the marts and renders the dashboard.**

```sh
docker compose run --build --rm pipeline
```

Open [the dashboard](dashboard/index.html) locally in a browser, or run `Start-Process .\dashboard\index.html` in PowerShell. All views and the recommendation work offline. On a new snapshot, place the new source file at the same path and run the command again. The refresh replaces the previous snapshot. A failed validation stops publication of the warehouse, CSVs and dashboard.

## Pipeline and lineage

```mermaid
flowchart LR
    csv["IBM Telco CSV"] --> raw["DuckDB · raw.telco_churn"]
    raw --> stg["staging.stg_telco_customers"]
    stg --> dim["marts.dim_customers"]
    dim --> agg["KPI, driver, revenue and at-risk marts"]
    dim --> ex["CSV exports"]
    agg --> ex
    ex --> dash["Dashboard + recommendation"]
```

- **Raw.** All 21 source columns load as text with their original names. The input CSV stays untouched.
- **Staging.** Column names become snake_case, numeric fields receive explicit types, and binary Yes/No fields get boolean values. Service statuses such as `No internet service` remain available for analysis. The sample contains 11 new accounts with a blank `TotalCharges`. Staging stores these as SQL `NULL` because there is no historical charge to report. A malformed charge or an unexplained blank on a billed account fails validation.
- **Marts.** One row per customer in `dim_customers` carries the tenure bucket, monthly charge band and service count. Seven summary tables cover overall KPIs, four customer breakdowns, lost versus retained charges, and the three mutually exclusive groups in the at-risk pool.
- **Delivery.** [The exports](exports/) contain all eight mart tables. [The dashboard generator](src/build_dashboard.py) reads the summaries so the charts and recommendation use the same tested numbers.

![Generated dbt lineage showing the raw source, staging view, customer mart and seven summary marts](docs/images/lineage.png)

Open `dbt/target/static_index.html` after a build for the model catalog, column descriptions and interactive lineage. To browse the docs over HTTP, run the service below, then open [dbt docs on localhost](http://localhost:8080). Press Ctrl+C to stop it.

```sh
docker compose --profile docs up docs
```

## Dashboard views

**Overview** gives the churn rate, customer counts and lost monthly charges. **Drivers** compares the contract, tenure, payment and internet segments. Use the customer counts alongside the percentages to distinguish large, costly segments from small groups with high churn.

![Drivers view comparing churn across customer segments](docs/images/drivers.png)

**At risk** ranks active exposure among the target groups. The **Recommendation** page connects the leading group to its observed churn and proposes a pilot with a holdout. The amounts below are monthly charges attached to reachable customers. Any savings would have to be measured in the pilot.

![At-risk view ranking the retained charges in the three targeting groups](docs/images/at-risk.png)

[View the one-page recommendation](docs/images/recommendation.png)

## Checks you can rerun

```sh
docker compose run --rm pipeline dbt test --project-dir dbt --profiles-dir dbt
docker compose run --rm pipeline python -m unittest discover -s tests
```

A clean Docker build and a repeat build each passed 180 dbt data tests and produced byte-identical CSVs and dashboard HTML. Three Python tests cover ingestion and recommendation behavior.

The dbt tests check customer ID uniqueness and completeness, valid contract types, nonnegative tenure, positive monthly charges, churn percentages from 0 through 100, and row counts from raw to staging to the customer mart. Summary and risk-pool reconciliation tests check the dashboard totals against their source. The ingestion test exercises leading zeros, whitespace, empty CSV fields, and preservation of an existing raw table when an empty refresh fails.

[dbt models and column definitions](dbt/models/) · [Reconciliation and range tests](dbt/tests/) · [Pipeline entry point](src/run_pipeline.py)
