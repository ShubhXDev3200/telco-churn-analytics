select
    tenure_bucket,
    tenure_bucket_order,
    {{ churn_segment_metrics() }}
from {{ ref('dim_customers') }}
group by tenure_bucket, tenure_bucket_order
order by tenure_bucket_order
