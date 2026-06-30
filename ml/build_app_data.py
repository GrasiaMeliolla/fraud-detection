"""
build_app_data.py — train the provider-fraud model and export the lean artifacts
the serverless backend ships to Vercel.

We do NOT ship scikit-learn, joblib, or the raw dataset to production. We train a
logistic regression here, then export only its coefficients + scaler params as JSON.
The backend scores providers in pure Python (a dot product + sigmoid) — no numpy,
no sklearn at runtime.

Run:  python ml/build_app_data.py
Reads:   data/{labels,inpatient,outpatient}.csv   (downloaded by the notebook)
Writes:  api/data/model.json              (coefficients, scaler, thresholds, metrics)
         api/data/test_providers.json     (held-out providers — the web app's test set)
         test_providers.csv               (full held-out set, for manual testing)
"""
from __future__ import annotations
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, average_precision_score

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "api" / "data"

FEATURES = ["n_claims", "n_patients", "n_physicians", "total_reimb", "mean_reimb",
            "inpatient_ratio", "mean_deductible", "mean_claim_days",
            "claims_per_patient", "reimb_per_patient", "claims_per_physician"]
# heavily skewed positive features -> log1p before scaling (ratios/shares left as-is)
LOG_FEATURES = ["n_claims", "n_patients", "n_physicians", "total_reimb", "mean_reimb",
                "mean_deductible", "claims_per_patient", "reimb_per_patient", "claims_per_physician"]

LABELS = {
    "n_claims": "Claims filed", "n_patients": "Unique patients",
    "n_physicians": "Attending physicians", "total_reimb": "Total reimbursed ($)",
    "mean_reimb": "Avg per claim ($)", "inpatient_ratio": "Inpatient share",
    "mean_deductible": "Avg deductible ($)", "mean_claim_days": "Avg claim length (days)",
    "claims_per_patient": "Claims per patient", "reimb_per_patient": "$ per patient",
    "claims_per_physician": "Claims per physician",
}


def build_providers() -> pd.DataFrame:
    labels = pd.read_csv(DATA / "labels.csv")
    ip = pd.read_csv(DATA / "inpatient.csv")
    op = pd.read_csv(DATA / "outpatient.csv")
    for d in (ip, op):
        d["InscClaimAmtReimbursed"] = pd.to_numeric(d["InscClaimAmtReimbursed"], errors="coerce").fillna(0)
        d["DeductibleAmtPaid"] = pd.to_numeric(d["DeductibleAmtPaid"], errors="coerce").fillna(0)
    ip["is_inpatient"], op["is_inpatient"] = 1, 0
    cols = ["Provider", "ClaimID", "BeneID", "InscClaimAmtReimbursed", "DeductibleAmtPaid",
            "AttendingPhysician", "ClaimStartDt", "ClaimEndDt", "is_inpatient"]
    claims = pd.concat([ip[cols], op[cols]], ignore_index=True)
    claims["claim_days"] = (pd.to_datetime(claims.ClaimEndDt) - pd.to_datetime(claims.ClaimStartDt)).dt.days

    g = claims.groupby("Provider")
    prov = pd.DataFrame({
        "n_claims": g.ClaimID.count(),
        "n_patients": g.BeneID.nunique(),
        "n_physicians": g.AttendingPhysician.nunique(),
        "total_reimb": g.InscClaimAmtReimbursed.sum(),
        "mean_reimb": g.InscClaimAmtReimbursed.mean(),
        "inpatient_ratio": g.is_inpatient.mean(),
        "mean_deductible": g.DeductibleAmtPaid.mean(),
        "mean_claim_days": g.claim_days.mean(),
    }).reset_index()
    prov["claims_per_patient"] = prov.n_claims / prov.n_patients
    prov["reimb_per_patient"] = prov.total_reimb / prov.n_patients
    prov["claims_per_physician"] = prov.n_claims / prov.n_physicians.clip(lower=1)
    prov = prov.merge(labels, on="Provider")
    prov["y"] = (prov.PotentialFraud == "Yes").astype(int)
    return prov.fillna(0)


def transform(df: pd.DataFrame) -> np.ndarray:
    X = df[FEATURES].astype(float).copy()
    for c in LOG_FEATURES:
        X[c] = np.log1p(X[c].clip(lower=0))
    return X.values


def main() -> None:
    prov = build_providers()
    Xtr_df, Xte_df, ytr, yte = train_test_split(
        prov, prov.y, test_size=0.3, stratify=prov.y, random_state=42)

    Xtr, Xte = transform(Xtr_df), transform(Xte_df)
    scaler = StandardScaler().fit(Xtr)
    clf = LogisticRegression(max_iter=2000, class_weight="balanced").fit(scaler.transform(Xtr), ytr)

    proba_te = clf.predict_proba(scaler.transform(Xte))[:, 1]
    roc = roc_auc_score(yte, proba_te)
    pr = average_precision_score(yte, proba_te)
    ranked = pd.DataFrame({"y": yte.values, "p": proba_te}).sort_values("p", ascending=False)
    prec50 = ranked.head(50).y.mean()

    # probability tiers from the score distribution across all providers
    proba_all = clf.predict_proba(scaler.transform(transform(prov)))[:, 1]
    t_high, t_med, t_low = (float(np.quantile(proba_all, q)) for q in (0.90, 0.75, 0.50))

    model = {
        "version": "2.0-healthcare-provider-fraud",
        "feature_order": FEATURES,
        "log_features": LOG_FEATURES,
        "scaler_mean": [round(float(x), 6) for x in scaler.mean_],
        "scaler_scale": [round(float(x), 6) for x in scaler.scale_],
        "coef": [round(float(x), 6) for x in clf.coef_[0]],
        "intercept": round(float(clf.intercept_[0]), 6),
        "tier_thresholds": {"high": round(t_high, 4), "medium": round(t_med, 4), "low": round(t_low, 4)},
        "feature_labels": LABELS,
        "metrics": {
            "roc_auc": round(float(roc), 3), "pr_auc": round(float(pr), 3),
            "precision_at_50": round(float(prec50), 3),
            "n_train": int(len(ytr)), "n_test": int(len(yte)),
            "fraud_rate": round(float(prov.y.mean()), 3),
        },
    }

    # ---- held-out providers = the web app's test set ----
    test = Xte_df.copy()
    test["score"] = proba_te
    test = test.sort_values("score", ascending=False)

    def row(r):
        return {
            "provider": r.Provider,
            "actual": "Yes" if r.y == 1 else "No",
            "score": round(float(r.score), 4),
            "features": {f: round(float(getattr(r, f)), 2) for f in FEATURES},
        }

    # curated subset for the dashboard: every fraud provider + a sample of clean ones
    fraud = test[test.y == 1]
    clean = test[test.y == 0].sample(min(250, (test.y == 0).sum()), random_state=42)
    curated = pd.concat([fraud, clean]).sort_values("score", ascending=False)
    test_providers = [row(r) for r in curated.itertuples()]

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "model.json").write_text(json.dumps(model))
    (OUT / "test_providers.json").write_text(json.dumps(test_providers))
    # full held-out set as CSV for manual testing
    Xte_df.assign(score=proba_te.round(4))[["Provider", *FEATURES, "PotentialFraud", "score"]] \
        .sort_values("score", ascending=False).to_csv(ROOT / "test_providers.csv", index=False)

    print(f"Providers: {len(prov):,} ({prov.y.sum()} fraud)  | "
          f"train {model['metrics']['n_train']:,} / test {model['metrics']['n_test']:,}")
    print(f"Model: ROC AUC {model['metrics']['roc_auc']} | PR AUC {model['metrics']['pr_auc']} | "
          f"precision@50 {model['metrics']['precision_at_50']}")
    print(f"Wrote api/data/model.json ({(OUT/'model.json').stat().st_size/1024:.1f} KB), "
          f"test_providers.json ({len(test_providers)} rows, "
          f"{(OUT/'test_providers.json').stat().st_size/1024:.0f} KB), test_providers.csv")


if __name__ == "__main__":
    main()
