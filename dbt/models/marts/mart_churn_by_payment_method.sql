select
    payment_method,
    {{ churn_segment_metrics() }}
from {{ ref('dim_customers') }}
group by payment_method
order by churn_rate_pct desc, payment_method
