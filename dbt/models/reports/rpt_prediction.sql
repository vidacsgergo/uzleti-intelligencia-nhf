-- rpt_prediction: esemeny-szintu predikcio + teny + attributumok (4. dashboard).
-- "Elorejelzes vs. teny" es "legkockazatosabb utvonalak/idopontok".

select
    p.delay_key,
    p.min_delay,
    p.is_significant_actual,
    p.prob_significant,
    p.pred_significant,
    -- A talalat/tevesztes tipusa (predikcio vs. teny kiertekeleshez).
    case
        when p.pred_significant = 1 and p.is_significant_actual = 1 then 'True Positive'
        when p.pred_significant = 0 and p.is_significant_actual = 0 then 'True Negative'
        when p.pred_significant = 1 and p.is_significant_actual = 0 then 'False Positive'
        else 'False Negative'
    end as prediction_outcome,

    r.mode_name,
    r.event_ts,
    r.season,
    r.day_part,
    r.route,
    r.cause_category,
    r.temp_band,
    r.is_snowing
from {{ source('dwh', 'pred_delay') }} p
join {{ ref('rpt_delays') }} r on p.delay_key = r.delay_key