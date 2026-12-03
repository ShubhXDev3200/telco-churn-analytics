select
    internet_service,
    {{ churn_segment_metrics() }}
from {{ ref('dim_customers') }}
group by internet_service
order by churn_rate_pct desc, internet_service
