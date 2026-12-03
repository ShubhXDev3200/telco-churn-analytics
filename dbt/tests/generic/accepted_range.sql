{% test accepted_range(model, column_name, min_value=none, max_value=none, inclusive_min=true, inclusive_max=true) %}

with validation as (
    select
        {{ column_name }} as value_field
    from {{ model }}
    where {{ column_name }} is not null
),

validation_errors as (
    select
        value_field
    from validation
    where 1 = 0
        {% if min_value is not none %}
        or value_field {% if inclusive_min %}<{% else %}<={% endif %} {{ min_value }}
        {% endif %}
        {% if max_value is not none %}
        or value_field {% if inclusive_max %}>{% else %}>={% endif %} {{ max_value }}
        {% endif %}
)

select *
from validation_errors

{% endtest %}
