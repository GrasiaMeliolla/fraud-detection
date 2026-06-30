"""
Healthcare Provider Fraud Detection — AI-services backend (Vercel Python Function).

The model is a logistic regression trained in ml/build_app_data.py. We ship only its
coefficients + scaler params as JSON and score providers in pure Python (dot product +
sigmoid) — no scikit-learn, no numpy, no raw dataset in production. Claude turns the
model's evidence into reviewer-facing reasoning when ANTHROPIC_API_KEY is set.

HARD RULE: high == route to a human reviewer, NEVER auto-reject a provider.

Local dev:
    uvicorn api.index:app --reload --port 8000
Vercel:
    exposed automatically as a Python Function at /api/* (see vercel.json).
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
from typing import Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

DATA_DIR = Path(__file__).resolve().parent / "data"
MODEL = json.loads((DATA_DIR / "model.json").read_text())
TEST_PROVIDERS = json.loads((DATA_DIR / "test_providers.json").read_text())

FEATURES = MODEL["feature_order"]
LOG_FEATURES = set(MODEL["log_features"])
MEAN = MODEL["scaler_mean"]
SCALE = MODEL["scaler_scale"]
COEF = MODEL["coef"]
INTERCEPT = MODEL["intercept"]
TIERS = MODEL["tier_thresholds"]
LABELS = MODEL["feature_labels"]

LLM_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-haiku-4-5-20251001")
RISK_ACTION = {"high": "send to human review", "medium": "request documentation",
               "low": "monitor", "none": "no action"}


# --------------------------------------------------------------------------- #
#  Pure-Python logistic-regression scoring
# --------------------------------------------------------------------------- #
class Provider(BaseModel):
    n_claims: float = 0
    n_patients: float = 0
    n_physicians: float = 0
    total_reimb: float = 0
    mean_reimb: float = 0
    inpatient_ratio: float = 0
    mean_deductible: float = 0
    mean_claim_days: float = 0
    claims_per_patient: float = 0
    reimb_per_patient: float = 0
    claims_per_physician: float = 0
    provider: Optional[str] = None


def _tier(p: float) -> str:
    if p >= TIERS["high"]:
        return "high"
    if p >= TIERS["medium"]:
        return "medium"
    if p >= TIERS["low"]:
        return "low"
    return "none"


def score(features: dict) -> dict:
    """Return fraud probability, risk tier, and the top contributing features."""
    contributions = []
    logit = INTERCEPT
    for i, name in enumerate(FEATURES):
        raw = float(features.get(name, 0) or 0)
        x = math.log1p(max(raw, 0.0)) if name in LOG_FEATURES else raw
        z = (x - MEAN[i]) / SCALE[i] if SCALE[i] else 0.0
        c = COEF[i] * z
        logit += c
        contributions.append({"feature": name, "label": LABELS[name],
                              "value": round(raw, 2), "contribution": round(c, 3)})
    prob = 1.0 / (1.0 + math.exp(-logit))
    tier = _tier(prob)
    # the features pushing this provider toward fraud, most influential first
    drivers = sorted([c for c in contributions if c["contribution"] > 0.05],
                     key=lambda c: c["contribution"], reverse=True)[:4]
    return {"score": round(prob, 4), "tier": tier, "action": RISK_ACTION[tier],
            "drivers": drivers, "contributions": contributions}


# --------------------------------------------------------------------------- #
#  Reasoning layer — Claude, with an offline-safe template fallback
# --------------------------------------------------------------------------- #
def _template_reason(prov: Provider, result: dict) -> dict:
    drivers = result["drivers"]
    if drivers:
        top = "; ".join(f"{d['label']} = {d['value']:,}" for d in drivers[:3])
        body = f"Flagged mainly by: {top}."
    else:
        body = "No feature stands out; the provider's pattern looks ordinary."
    summary = (f"Provider scored {result['score']:.0%} fraud probability "
               f"({result['tier'].upper()}). {body} "
               f"Recommended action: {RISK_ACTION[result['tier']]}.")
    return {"summary": summary, "llm_model": "template", "llm_tokens": 0, "llm_cost": 0.0}


def reason(prov: Provider, result: dict) -> dict:
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return _template_reason(prov, result)
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=key)
        prompt = (
            "You support a healthcare-claims fraud review team. A logistic-regression model "
            "scored one provider for fraud risk from their aggregate claim behaviour. Using the "
            "model's score and its top contributing features, write a 2-3 sentence reviewer note "
            "explaining why this provider is or isn't worth investigating, ending with a "
            "recommended action (send to human review / request documentation / monitor / no action). "
            "Never recommend punishing the provider automatically; high risk means a human reviews it. "
            "Return ONLY JSON with keys: summary.\n"
            f"Provider: {prov.provider or 'unknown'}. "
            f"Score: {result['score']:.3f} ({result['tier']}).\n"
            f"Top features: {json.dumps(result['drivers'])}"
        )
        msg = client.messages.create(model=LLM_MODEL, max_tokens=300,
                                     messages=[{"role": "user", "content": prompt}])
        text = msg.content[0].text.strip()
        if text.startswith("```"):
            text = text.split("```")[1].lstrip("json").strip()
        data = json.loads(text)
        data.update(llm_model=LLM_MODEL,
                    llm_tokens=msg.usage.input_tokens + msg.usage.output_tokens,
                    llm_cost=round(msg.usage.output_tokens * 4e-6 + msg.usage.input_tokens * 1e-6, 6))
        return data
    except Exception as e:
        d = _template_reason(prov, result)
        d["summary"] += f" [reasoning fallback: {type(e).__name__}]"
        return d


# --------------------------------------------------------------------------- #
#  Precompute scores for the test providers (instant dashboard, offline)
# --------------------------------------------------------------------------- #
def _score_test_set() -> list[dict]:
    out = []
    for p in TEST_PROVIDERS:
        r = score(p["features"])
        out.append({"provider": p["provider"], "actual": p["actual"],
                    "features": p["features"], **r})
    out.sort(key=lambda x: x["score"], reverse=True)
    return out


SCORED_TEST = _score_test_set()


# --------------------------------------------------------------------------- #
#  FastAPI app
# --------------------------------------------------------------------------- #
app = FastAPI(title="Healthcare Provider Fraud Detection", version="2.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "model": LLM_MODEL,
            "ai_enabled": bool(os.environ.get("ANTHROPIC_API_KEY")),
            "model_version": MODEL["version"], "test_rows": len(SCORED_TEST)}


@app.get("/api/meta")
def meta() -> dict:
    return {"features": FEATURES, "feature_labels": LABELS,
            "tier_thresholds": TIERS, "metrics": MODEL["metrics"]}


@app.get("/api/providers")
def providers() -> dict:
    """Precomputed scores for the held-out test providers (predicted vs actual)."""
    return {"providers": SCORED_TEST, "count": len(SCORED_TEST), "metrics": MODEL["metrics"]}


@app.post("/api/score")
def score_one(prov: Provider) -> dict:
    """Score one provider live: model probability + drivers + Claude reasoning."""
    result = score(prov.model_dump())
    result["reasoning"] = reason(prov, result)
    result["provider"] = prov.provider
    return result


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
