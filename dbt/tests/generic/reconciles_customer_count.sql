{% test reconciles_customer_count(model, column_name, source_model_name='stg_telco_customers') %}

with mart_total as (
    select
        coalesce(sum({{ column_name }}), 0) as mart_customer_count
    from {{ model }}
),

staging_total as (
    select
        count(*) as staging_customer_count
    from {{ ref(source_model_name) }}
)

select
    mart_total.mart_customer_count,
    staging_total.staging_customer_count
from mart_total
cross join staging_total
where mart_total.mart_customer_count != staging_total.staging_customer_count

{% endtest %}
