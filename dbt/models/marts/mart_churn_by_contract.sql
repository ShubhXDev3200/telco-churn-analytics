select
    contract,
    {{ churn_segment_metrics() }}
from {{ ref('dim_customers') }}
group by contract
order by churn_rate_pct desc, contract
