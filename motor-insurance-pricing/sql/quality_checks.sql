-- Data-quality checks. Each query returns ONE number: the count of rows that
-- break the rule. A clean table returns 0 for every "must be 0" check.
-- name: total_rows
SELECT COUNT(*) FROM policies;
-- name: duplicate_policy_ids (must be 0)
SELECT COUNT(*) - COUNT(DISTINCT policy_id) FROM policies;
-- name: exposure_outside_0_1 (must be 0)
SELECT COUNT(*) FROM policies WHERE exposure <= 0 OR exposure > 1;
-- name: claim_flag_inconsistent (must be 0)
SELECT COUNT(*) FROM policies WHERE (clm = 1) <> (numclaims > 0);
-- name: cost_without_claim (must be 0)
SELECT COUNT(*) FROM policies WHERE numclaims = 0 AND claimcst0 > 0;
-- name: claim_without_cost (must be 0)
SELECT COUNT(*) FROM policies WHERE numclaims > 0 AND claimcst0 <= 0;
-- name: negative_values (must be 0)
SELECT COUNT(*) FROM policies WHERE veh_value < 0 OR claimcst0 < 0 OR numclaims < 0;
-- name: invalid_categories (must be 0)
SELECT COUNT(*) FROM policies
WHERE gender NOT IN ('F','M') OR area NOT IN ('A','B','C','D','E','F')
   OR agecat NOT BETWEEN 1 AND 6 OR veh_age NOT BETWEEN 1 AND 4;
-- name: zero_vehicle_value (flag, not an error)
SELECT COUNT(*) FROM policies WHERE veh_value = 0;
