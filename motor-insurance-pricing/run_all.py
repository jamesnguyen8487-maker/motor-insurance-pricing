"""Run the whole project: load -> quality checks -> SQL analysis -> GLMs -> charts."""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from src import db, model  # noqa: E402

OUT = ROOT / "output"
BLUE, ORANGE, GREY = "#1f4e79", "#d9822b", "#8c8c8c"


def main():
    OUT.mkdir(exist_ok=True)
    raw = db.read_raw()
    con = db.build_database(raw, OUT / "policies.db")

    # 1. Data quality
    checks = db.run_quality_checks(con)
    (OUT / "quality_checks.json").write_text(json.dumps(checks, indent=2))
    print("=== Data-quality checks ===")
    for k, v in checks.items():
        print(f"{k:28s} {v}")

    # 2. SQL analysis
    tables = db.run_analysis(con)
    print("\n=== SQL analysis ===")
    for name, t in tables.items():
        t.to_csv(OUT / f"sql_{name}.csv", index=False)
        print(f"\n-- {name}\n{t.to_string(index=False)}")

    # 3. GLMs
    df = model.add_features(raw)
    train, test = model.train_test_split(df)
    freq = model.fit_frequency(train)
    sev = model.fit_severity(train)
    freq_rel, sev_rel = model.relativities(freq), model.relativities(sev)
    freq_rel.to_csv(OUT / "frequency_relativities.csv")
    sev_rel.to_csv(OUT / "severity_relativities.csv")

    pred_test = freq.predict(test, offset=test["log_exposure"])
    null_mu = test["exposure"] * train["numclaims"].sum() / train["exposure"].sum()
    dev_model = model.poisson_deviance(test["numclaims"], pred_test)
    dev_null = model.poisson_deviance(test["numclaims"], null_mu)
    lift = model.lift_table(test, pred_test.values)
    lift.to_csv(OUT / "lift_table_test.csv")
    g = model.gini(test, pred_test.values)

    sev_pred = sev.predict(test)
    pure_premium = (pred_test / test["exposure"]) * sev_pred
    summary = {
        "train_policies": int(len(train)), "test_policies": int(len(test)),
        "test_actual_claims": int(test["numclaims"].sum()),
        "test_predicted_claims": round(float(pred_test.sum()), 1),
        "test_poisson_deviance_model": round(dev_model, 1),
        "test_poisson_deviance_null": round(dev_null, 1),
        "deviance_reduction_pct": round(100 * (1 - dev_model / dev_null), 2),
        "test_gini": round(g, 3),
        "top_vs_bottom_decile_actual_freq_ratio":
            round(float(lift["actual_freq"].iloc[-1] / lift["actual_freq"].iloc[0]), 2),
        "test_actual_cost": round(float(test["claimcst0"].sum()), 0),
        "test_predicted_cost": round(float((pure_premium * test["exposure"]).sum()), 0),
        "freq_aic": round(float(freq.aic), 1), "sev_aic": round(float(sev.aic), 1),
    }
    (OUT / "model_summary.json").write_text(json.dumps(summary, indent=2))
    print("\n=== Frequency relativities (base: driver age band 3, area A, vehicle age 1, "
          "SEDAN, <10k, female) ===\n", freq_rel.to_string())
    print("\n=== Severity relativities ===\n", sev_rel.to_string())
    print("\n=== Test-set lift table ===\n", lift.to_string())
    print("\n=== Model summary ===\n", json.dumps(summary, indent=2))

    # 4. Charts
    age = tables["by_driver_age"]
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(age["agecat"].astype(str), age["frequency"], color=BLUE)
    ax.axhline(tables["portfolio_summary"]["frequency"][0], color=GREY, ls="--", lw=1,
               label="Portfolio average")
    ax.set_xlabel("Driver age band (1 = youngest, 6 = oldest)")
    ax.set_ylabel("Claims per policy-year")
    ax.set_title("Claim frequency falls with driver age")
    ax.legend(frameon=False)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout(); fig.savefig(OUT / "frequency_by_driver_age.png", dpi=150); plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4))
    x = np.arange(1, len(lift) + 1)
    ax.bar(x - 0.2, lift["actual_freq"], width=0.4, color=BLUE, label="Actual")
    ax.bar(x + 0.2, lift["predicted_freq"], width=0.4, color=ORANGE, label="Predicted")
    ax.set_xticks(x)
    ax.set_xlabel("Test-set decile of predicted risk (1 = lowest)")
    ax.set_ylabel("Claims per policy-year")
    ax.set_title("Frequency model on unseen test data")
    ax.legend(frameon=False)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout(); fig.savefig(OUT / "lift_chart_test.png", dpi=150); plt.close(fig)

    rows = [r for r in freq_rel.index if r.startswith("C(agecat")]
    levels = ["1", "2", "3 (base)", "4", "5", "6"]
    vals, lo, hi = [], [], []
    for lvl in ["1", "2", None, "4", "5", "6"]:
        if lvl is None:
            vals.append(1.0); lo.append(1.0); hi.append(1.0); continue
        r = [k for k in rows if k.endswith(f"[T.{lvl}]")][0]
        vals.append(freq_rel.loc[r, "relativity"])
        lo.append(freq_rel.loc[r, "lower_95"]); hi.append(freq_rel.loc[r, "upper_95"])
    vals, lo, hi = map(np.array, (vals, lo, hi))
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.errorbar(levels, vals, yerr=[vals - lo, hi - vals], fmt="o", color=BLUE, capsize=4)
    ax.axhline(1, color=GREY, ls="--", lw=1)
    ax.set_xlabel("Driver age band")
    ax.set_ylabel("Frequency multiplier vs band 3")
    ax.set_title("GLM driver-age relativities (95% intervals)")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout(); fig.savefig(OUT / "driver_age_relativities.png", dpi=150); plt.close(fig)
    con.close()
    print("\nDone. Outputs in output/")


if __name__ == "__main__":
    main()
