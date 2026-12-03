{% test matches_row_count(model, compare_to) %}
with counts as (
    select
        (select count(*) from {{ model }}) as actual_rows,
        (select count(*) from {{ compare_to }}) as expected_rows
)
select * from counts
where actual_rows != expected_rows
{% endtest %}
