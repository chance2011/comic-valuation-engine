{{ config(materialized='table', schema='silver') }}

WITH raw_data AS (
    SELECT * FROM {{ source('bronze', 'raw_comic_sales') }}
)

SELECT
    sale_id,
    issue_title,
    era,
    raw_grade_text,
    -- Extract grading company (CGC, CBCS, or Raw/Ungraded)
    CASE
        WHEN raw_grade_text ILIKE '%CGC%' THEN 'CGC'
        WHEN raw_grade_text ILIKE '%CBCS%' THEN 'CBCS'
        ELSE 'Raw'
    END AS grading_company,
    -- Detect Signature Series (SS)
    CASE
        WHEN raw_grade_text ILIKE '%SS%' THEN TRUE
        ELSE FALSE
    END AS is_signed,
    -- Standardize text and numeric grades into a clean float
    CASE
        WHEN raw_grade_text ILIKE '%Near Mint/Mint%' THEN 9.8
        ELSE TRY_CAST(REGEXP_EXTRACT(raw_grade_text, '([0-9]+\.[0-9]+|[0-9]+)', 1) AS DOUBLE)
    END AS grade_numeric,
    census_population,
    is_first_appearance,
    sale_price
FROM raw_data
