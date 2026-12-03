{% macro yes_no(column) -%}
    case trim("{{ column }}") when 'Yes' then true when 'No' then false end
{%- endmacro %}
