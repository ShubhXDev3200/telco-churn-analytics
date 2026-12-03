select
    nullif(trim("customerID"), '') as customer_id,
    trim("gender") as gender,
    case trim("SeniorCitizen") when '1' then 1 when '0' then 0 end as senior_citizen,
    {{ yes_no('Partner') }} as partner,
    {{ yes_no('Dependents') }} as dependents,
    case when regexp_full_match(trim("tenure"), '[+-]?[0-9]+')
        then cast(trim("tenure") as integer) end as tenure,
    {{ yes_no('PhoneService') }} as phone_service,
    trim("MultipleLines") as multiple_lines,
    trim("InternetService") as internet_service,
    trim("OnlineSecurity") as online_security,
    trim("OnlineBackup") as online_backup,
    trim("DeviceProtection") as device_protection,
    trim("TechSupport") as tech_support,
    trim("StreamingTV") as streaming_tv,
    trim("StreamingMovies") as streaming_movies,
    trim("Contract") as contract,
    {{ yes_no('PaperlessBilling') }} as paperless_billing,
    trim("PaymentMethod") as payment_method,
    cast(trim("MonthlyCharges") as decimal(10, 2)) as monthly_charges,
    -- New accounts may have no historical bill. Preserve that distinction from a zero bill.
    cast(nullif(trim("TotalCharges"), '') as decimal(10, 2)) as total_charges,
    trim("Churn") as churn,
    senior_citizen = 1 as is_senior_citizen,
    {{ yes_no('Churn') }} as is_churned
from {{ source('raw', 'telco_churn') }}
