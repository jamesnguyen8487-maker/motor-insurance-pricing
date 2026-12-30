-- name: portfolio_summary
-- Whole-portfolio totals. Frequency = claims per policy-year of exposure.
SELECT COUNT(*)                                   AS policies,
       ROUND(SUM(exposure), 1)                    AS policy_years,
       SUM(numclaims)                             AS claims,
       ROUND(SUM(numclaims) / SUM(exposure), 4)   AS frequency,
       ROUND(SUM(claimcst0) / SUM(numclaims), 0)  AS avg_cost_per_claim,
       ROUND(SUM(claimcst0) / SUM(exposure), 0)   AS pure_premium
FROM policies;

-- name: by_driver_age
-- Claim frequency, severity and pure premium by driver age band.
SELECT agecat,
       COUNT(*)                                   AS policies,
       ROUND(SUM(exposure), 1)                    AS policy_years,
       SUM(numclaims)                             AS claims,
       ROUND(SUM(numclaims) / SUM(exposure), 4)   AS frequency,
       ROUND(SUM(claimcst0) / SUM(numclaims), 0)  AS avg_cost_per_claim,
       ROUND(SUM(claimcst0) / SUM(exposure), 0)   AS pure_premium
FROM policies
GROUP BY agecat
ORDER BY agecat;

-- name: by_area
SELECT area,
       ROUND(SUM(exposure), 1)                    AS policy_years,
       SUM(numclaims)                             AS claims,
       ROUND(SUM(numclaims) / SUM(exposure), 4)   AS frequency,
       ROUND(SUM(claimcst0) / SUM(numclaims), 0)  AS avg_cost_per_claim,
       ROUND(SUM(claimcst0) / SUM(exposure), 0)   AS pure_premium
FROM policies
GROUP BY area
ORDER BY area;

-- name: by_vehicle_age
SELECT veh_age,
       ROUND(SUM(exposure), 1)                    AS policy_years,
       SUM(numclaims)                             AS claims,
       ROUND(SUM(numclaims) / SUM(exposure), 4)   AS frequency,
       ROUND(SUM(claimcst0) / SUM(numclaims), 0)  AS avg_cost_per_claim
FROM policies
GROUP BY veh_age
ORDER BY veh_age;

-- name: body_type_ranking
-- Window function: rank body types (with at least 500 policy-years) by frequency,
-- and show each type's share of all claims.
WITH body AS (
    SELECT veh_body,
           SUM(exposure)  AS policy_years,
           SUM(numclaims) AS claims
    FROM policies
    GROUP BY veh_body
)
SELECT veh_body,
       ROUND(policy_years, 1)                                       AS policy_years,
       claims,
       ROUND(claims / policy_years, 4)                              AS frequency,
       RANK() OVER (ORDER BY claims / policy_years DESC)            AS freq_rank,
       ROUND(100.0 * claims / SUM(claims) OVER (), 1)               AS pct_of_all_claims
FROM body
WHERE policy_years >= 500
ORDER BY freq_rank;

-- name: large_claims
-- How concentrated is cost? Share of total cost from the largest 5% of claims.
WITH ranked AS (
    SELECT claimcst0,
           NTILE(20) OVER (ORDER BY claimcst0 DESC) AS band
    FROM policies
    WHERE numclaims > 0
)
SELECT ROUND(100.0 * SUM(CASE WHEN band = 1 THEN claimcst0 END) / SUM(claimcst0), 1)
           AS pct_cost_from_top_5pct_of_claimants
FROM ranked;
