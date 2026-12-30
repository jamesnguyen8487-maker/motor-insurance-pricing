-- One row per vehicle insurance policy (one policy year, 2004-05).
DROP TABLE IF EXISTS policies;
CREATE TABLE policies (
    policy_id   INTEGER PRIMARY KEY,
    veh_value   REAL    NOT NULL,          -- vehicle value, in $10,000s
    exposure    REAL    NOT NULL,          -- fraction of the year the policy was in force
    clm         INTEGER NOT NULL,          -- 1 if at least one claim, else 0
    numclaims   INTEGER NOT NULL,          -- number of claims in the year
    claimcst0   REAL    NOT NULL,          -- total claim cost ($), 0 if no claim
    veh_body    TEXT    NOT NULL,          -- body type (SEDAN, HBACK, UTE, ...)
    veh_age     INTEGER NOT NULL,          -- 1 = youngest vehicles ... 4 = oldest
    gender      TEXT    NOT NULL,          -- F / M
    area        TEXT    NOT NULL,          -- A ... F
    agecat      INTEGER NOT NULL           -- driver age band: 1 = youngest ... 6 = oldest
);
