select
    *,
    case
        when tenure <= 12 then 1
        when tenure <= 24 then 2
        when tenure <= 48 then 3
        when tenure <= 72 then 4
        else 5
    end as tenure_bucket_order,
    case tenure_bucket_order
        when 1 then '0-12 months'
        when 2 then '13-24 months'
        when 3 then '25-48 months'
        when 4 then '49-72 months'
        when 5 then '73+ months'
    end as tenure_bucket,
    case
        when monthly_charges < 40 then 'Under $40'
        when monthly_charges < 80 then '$40 to under $80'
        else '$80 and above'
    end as monthly_charge_band,
    phone_service::integer
        + (multiple_lines = 'Yes')::integer
        + (internet_service != 'No')::integer
        + (online_security = 'Yes')::integer
        + (online_backup = 'Yes')::integer
        + (device_protection = 'Yes')::integer
        + (tech_support = 'Yes')::integer
        + (streaming_tv = 'Yes')::integer
        + (streaming_movies = 'Yes')::integer as service_count
from {{ ref('stg_telco_customers') }}
order by customer_id
