with expected as (
    select
        case
            when internet_service = 'Fiber optic' and payment_method = 'Electronic check'
                then 'Fiber optic & Electronic check'
            when internet_service = 'Fiber optic' then 'Fiber optic only'
            else 'Electronic check only'
        end as risk_driver,
        count(*) as customers,
        count(*) filter (where is_churned) as churned_customers,
        count(*) filter (where not is_churned) as retained_customers,
        sum(case when is_churned then monthly_charges else 0 end) as lost_charges,
        sum(case when not is_churned then monthly_charges else 0 end) as retained_charges
    from {{ ref('stg_telco_customers') }}
    where contract = 'Month-to-month'
      and (internet_service = 'Fiber optic' or payment_method = 'Electronic check')
    group by risk_driver
    having count(*) filter (where not is_churned) > 0
)

select risk_driver
from expected
full outer join {{ ref('mart_at_risk_customers') }} as actual using (risk_driver)
where actual.customers is distinct from expected.customers
   or actual.churned_customers is distinct from expected.churned_customers
   or actual.customer_count is distinct from expected.retained_customers
   or actual.monthly_revenue_lost is distinct from expected.lost_charges
   or actual.total_monthly_charges is distinct from expected.retained_charges
   or actual.churn_rate_pct is distinct from round(100.0 * expected.churned_customers / expected.customers, 2)
