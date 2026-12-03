with expected as (
    select
        count(*) filter (where is_churned) as churned,
        count(*) filter (where not is_churned) as retained,
        sum(case when is_churned then monthly_charges else 0 end) as lost,
        sum(monthly_charges) as billed
    from {{ ref('stg_telco_customers') }}
),

dashboard_totals as (
    {% for mart in ['fct_churn_kpis', 'mart_churn_by_contract', 'mart_churn_by_tenure_bucket',
                    'mart_churn_by_payment_method', 'mart_churn_by_internet_service'] %}
    select
        '{{ mart }}' as mart,
        sum(churned_customers) as churned,
        sum(retained_customers) as retained,
        sum(monthly_revenue_lost) as lost,
        sum(total_monthly_revenue) as billed,
        count(*) filter (
            where churn_rate_pct is distinct from
                round(100.0 * churned_customers / (churned_customers + retained_customers), 2)
        ) as bad_rates
    from {{ ref(mart) }}
    union all
    {% endfor %}
    select
        'mart_revenue_lost_vs_retained' as mart,
        sum(case when churn_status = 'Churned' then customers else 0 end) as churned,
        sum(case when churn_status = 'Retained' then customers else 0 end) as retained,
        sum(case when churn_status = 'Churned' then total_monthly_revenue else 0 end) as lost,
        sum(total_monthly_revenue) as billed,
        0 as bad_rates
    from {{ ref('mart_revenue_lost_vs_retained') }}
)

select dashboard_totals.*
from dashboard_totals cross join expected
where dashboard_totals.churned is distinct from expected.churned
   or dashboard_totals.retained is distinct from expected.retained
   or dashboard_totals.lost is distinct from expected.lost
   or dashboard_totals.billed is distinct from expected.billed
   or bad_rates > 0
