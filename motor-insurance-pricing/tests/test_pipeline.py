import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src import db, model  # noqa: E402


@pytest.fixture(scope="module")
def raw():
    return db.read_raw()


@pytest.fixture(scope="module")
def con(raw):
    c = db.build_database(raw)
    yield c
    c.close()


def test_row_count_matches_source(raw, con):
    assert len(raw) == 67856
    assert con.execute("SELECT COUNT(*) FROM policies").fetchone()[0] == 67856


def test_quality_checks_pass_on_real_data(con):
    checks = db.run_quality_checks(con)
    must_be_zero = [k for k in checks if k not in ("total_rows", "zero_vehicle_value")]
    assert all(checks[k] == 0 for k in must_be_zero), checks


def test_quality_checks_catch_planted_errors(raw):
    bad = raw.head(100).copy()
    bad.loc[0, "exposure"] = 1.5                     # exposure out of range
    bad.loc[1, ["numclaims", "clm"]] = [0, 0]        # cost without a claim
    bad.loc[1, "claimcst0"] = 500.0
    bad.loc[2, "area"] = "Z"                         # invalid category
    c = db.build_database(bad)
    checks = db.run_quality_checks(c)
    assert checks["exposure_outside_0_1"] == 1
    assert checks["cost_without_claim"] == 1
    assert checks["invalid_categories"] == 1
    c.close()


def test_sql_frequency_matches_pandas(raw, con):
    sql = db.run_analysis(con)["by_driver_age"].set_index("agecat")["frequency"]
    g = raw.groupby("agecat")
    pandas_freq = (g["numclaims"].sum() / g["exposure"].sum()).round(4)
    pd.testing.assert_series_equal(sql, pandas_freq, check_names=False)


def test_poisson_glm_reproduces_total_claims_on_training_data(raw):
    # A Poisson GLM with an intercept fits total claims exactly on the data it was fitted to.
    df = model.add_features(raw)
    train, _ = model.train_test_split(df)
    freq = model.fit_frequency(train)
    assert freq.fittedvalues.sum() == pytest.approx(train["numclaims"].sum(), rel=1e-6)


def test_split_is_reproducible_and_disjoint(raw):
    df = model.add_features(raw)
    a_train, a_test = model.train_test_split(df)
    b_train, _ = model.train_test_split(df)
    assert a_train.index.equals(b_train.index)
    assert set(a_train.index).isdisjoint(a_test.index)
    assert len(a_train) + len(a_test) == len(df)


def test_poisson_deviance_zero_for_perfect_prediction():
    y = np.array([0, 1, 2, 0])
    assert model.poisson_deviance(y, np.where(y == 0, 1e-12, y)) == pytest.approx(0, abs=1e-6)
