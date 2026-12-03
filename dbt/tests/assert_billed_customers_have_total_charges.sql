select customer_id, tenure
from {{ ref('stg_telco_customers') }}
where tenure > 0 and total_charges is null
