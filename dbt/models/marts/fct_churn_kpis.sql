select
    'all_customers' as kpi_scope,
    {{ churn_segment_metrics('total_customers') }}
from {{ ref('dim_customers') }}
