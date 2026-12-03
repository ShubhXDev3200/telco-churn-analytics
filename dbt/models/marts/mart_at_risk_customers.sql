with candidates as (
    select
        case
            when internet_service = 'Fiber optic' and payment_method = 'Electronic check'
                then 'Fiber optic & Electronic check'
            when internet_service = 'Fiber optic' then 'Fiber optic only'
            else 'Electronic check only'
        end as risk_driver,
        is_churned,
        monthly_charges
    from {{ ref('dim_customers') }}
    where contract = 'Month-to-month'
      and (internet_service = 'Fiber optic' or payment_method = 'Electronic check')
),

groups as (
    select
        risk_driver,
        {{ churn_segment_metrics() }},
        sum(monthly_charges) filter (where not is_churned) as retained_monthly_charges,
        round(avg(monthly_charges) filter (where not is_churned), 2) as retained_avg_charges
    from candidates
    group by risk_driver
    having count(*) filter (where not is_churned) > 0
)

select
    risk_driver,
    retained_customers as customer_count,
    round(100.0 * retained_customers / sum(retained_customers) over (), 2) as pct_of_at_risk_customers,
    retained_monthly_charges as total_monthly_charges,
    retained_avg_charges as avg_monthly_charges,
    customers,
    churned_customers,
    churn_rate_pct,
    monthly_revenue_lost
from groups
order by total_monthly_charges desc, risk_driver
