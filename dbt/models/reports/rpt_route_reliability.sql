-- rpt_route_reliability: utvonalankenti megbizhatosagi mutatok.
-- "Legrosszabb utvonalak" rangsorhoz es KPI-khoz (1. dashboard).

select
    mode_name,
    route,
    count(*)                                   as delay_count,
    round(avg(min_delay), 1)                   as avg_delay_min,
    median(min_delay)                          as median_delay_min,
    round(100.0 * avg(case when is_significant then 1 else 0 end), 1) as significant_pct,
    sum(min_delay)                             as total_delay_min
from {{ ref('rpt_delays') }}
group by mode_name, route