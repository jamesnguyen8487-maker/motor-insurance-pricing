"""Frequency-severity GLMs, the standard way insurers price motor cover.

Frequency: Poisson GLM for the number of claims, with log(exposure) as an
offset so a policy in force for half a year is expected to have half the claims.
Severity:  Gamma GLM (log link) for the average cost per claim, fitted on
policies with at least one claim and weighted by their number of claims.
Pure premium (expected cost per policy-year) = frequency x severity.
"""
import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf

SEED = 42
TOP_BODIES = ["SEDAN", "HBACK", "STNWG", "UTE"]


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    # Group rare body types so every level has enough data.
    out["body"] = np.where(out["veh_body"].isin(TOP_BODIES), out["veh_body"], "OTHER")
    # Vehicle value bands ($10,000s); 0 values (53 policies) fall in the lowest band.
    out["value_band"] = pd.cut(out["veh_value"], bins=[-0.01, 1, 1.5, 2, 3, 100],
                               labels=["<10k", "10-15k", "15-20k", "20-30k", "30k+"])
    out["log_exposure"] = np.log(out["exposure"])
    return out


def train_test_split(df: pd.DataFrame, test_share=0.3, seed=SEED):
    rng = np.random.default_rng(seed)
    is_test = rng.random(len(df)) < test_share
    return df[~is_test].copy(), df[is_test].copy()


FREQ_FORMULA = ("numclaims ~ C(agecat, Treatment(3)) + C(area) + C(veh_age) "
                "+ C(body, Treatment('SEDAN')) + C(value_band) + C(gender)")
SEV_FORMULA = "avg_cost ~ C(agecat, Treatment(3)) + C(area) + C(veh_age) + C(gender)"


def fit_frequency(train: pd.DataFrame):
    return smf.glm(FREQ_FORMULA, data=train, family=sm.families.Poisson(),
                   offset=train["log_exposure"]).fit()


def fit_severity(train: pd.DataFrame):
    claims = train[train["numclaims"] > 0].copy()
    claims["avg_cost"] = claims["claimcst0"] / claims["numclaims"]
    return smf.glm(SEV_FORMULA, data=claims,
                   family=sm.families.Gamma(link=sm.families.links.Log()),
                   var_weights=claims["numclaims"]).fit()


def relativities(model) -> pd.DataFrame:
    """exp(coefficient) = multiplier vs the base level, with 95% interval."""
    ci = model.conf_int()
    rel = pd.DataFrame({"relativity": np.exp(model.params),
                        "lower_95": np.exp(ci[0]), "upper_95": np.exp(ci[1]),
                        "p_value": model.pvalues})
    return rel.round(3)


def poisson_deviance(y, mu) -> float:
    y, mu = np.asarray(y, float), np.asarray(mu, float)
    term = np.where(y > 0, y * np.log(np.where(y > 0, y, 1) / mu), 0.0)
    return float(2 * np.sum(term - (y - mu)))


def lift_table(test: pd.DataFrame, pred_claims: np.ndarray, n_groups=10) -> pd.DataFrame:
    """Sort test policies by predicted frequency, cut into equal-exposure deciles,
    and compare predicted with actual claims in each."""
    t = test[["exposure", "numclaims"]].copy()
    t["pred"] = pred_claims
    t["pred_freq"] = t["pred"] / t["exposure"]
    t = t.sort_values("pred_freq")
    cum = t["exposure"].cumsum() / t["exposure"].sum()
    t["decile"] = np.minimum((cum * n_groups).apply(np.ceil), n_groups).astype(int)
    g = t.groupby("decile").agg(policy_years=("exposure", "sum"),
                                actual_claims=("numclaims", "sum"),
                                predicted_claims=("pred", "sum"))
    g["actual_freq"] = g["actual_claims"] / g["policy_years"]
    g["predicted_freq"] = g["predicted_claims"] / g["policy_years"]
    return g.round(4)


def gini(test: pd.DataFrame, pred_claims: np.ndarray) -> float:
    """Normalised-by-exposure Gini on the test set: 0 = no better than random
    ordering of risks, higher = the model separates low and high risks better."""
    t = pd.DataFrame({"e": test["exposure"].values, "y": test["numclaims"].values,
                      "f": pred_claims / test["exposure"].values}).sort_values("f")
    x = np.concatenate([[0], t["e"].cumsum() / t["e"].sum()])
    y = np.concatenate([[0], t["y"].cumsum() / t["y"].sum()])
    area = np.trapezoid(y, x)
    return float(1 - 2 * area)
