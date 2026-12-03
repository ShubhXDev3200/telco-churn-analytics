with customers as (
    select
        case
            when is_churned then 'Churned'
            else 'Retained'
        end as churn_status,
        monthly_charges,
        total_charges
    from {{ ref('dim_customers') }}
),

grouped as (
    select
        churn_status,
        count(*) as customers,
        round(sum(monthly_charges), 2) as total_monthly_revenue,
        round(avg(monthly_charges), 2) as avg_monthly_charges,
        round(coalesce(sum(total_charges), 0), 2) as total_historical_charges
    from customers
    group by churn_status
),

totals as (
    select
        sum(customers) as all_customers,
        sum(total_monthly_revenue) as all_monthly_revenue
    from grouped
),

final as (
    select
        grouped.churn_status,
        grouped.customers,
        round(100.0 * grouped.customers / totals.all_customers, 2) as customer_share_pct,
        grouped.total_monthly_revenue,
        round(100.0 * grouped.total_monthly_revenue / totals.all_monthly_revenue, 2) as monthly_revenue_share_pct,
        grouped.avg_monthly_charges,
        grouped.total_historical_charges
    from grouped
    cross join totals
)

select *
from final
order by total_monthly_revenue desc
