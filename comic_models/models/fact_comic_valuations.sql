{{ config(materialized='table', schema='gold') }}

SELECT
    sale_id,
    issue_title,
    era,
    grading_company,
    is_signed,
    grade_numeric,
    census_population,
    -- Scarcity metric: lower census = higher scarcity score
    ROUND(10000.0 / NULLIF(census_population, 0), 4) AS scarcity_index,
    is_first_appearance,
    sale_price
FROM {{ ref('stg_comic_sales') }}
WHERE grade_numeric IS NOT NULL
  AND sale_price > 0
