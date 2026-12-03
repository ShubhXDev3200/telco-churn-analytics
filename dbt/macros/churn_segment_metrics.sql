{% macro churn_segment_metrics(customer_count_alias='customers') %}
    count(*) as {{ customer_count_alias }},
    count(*) filter (where is_churned) as churned_customers,
    count(*) filter (where not is_churned) as retained_customers,
    round(100.0 * count(*) filter (where is_churned) / count(*), 2) as churn_rate_pct,
    round(avg(monthly_charges), 2) as avg_monthly_charges,
    round(coalesce(sum(monthly_charges) filter (where is_churned), 0), 2) as monthly_revenue_lost,
    round(sum(monthly_charges), 2) as total_monthly_revenue
{% endmacro %}
