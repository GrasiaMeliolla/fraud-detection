# Healthcare Provider Fraud Detection — live demo app

Ranks healthcare **providers** by fraud risk from their aggregate claim behaviour. A logistic
regression scores each provider; **Claude writes the reviewer reasoning**; a human decides.
Ships to Vercel as a static frontend + one Python serverless function.

> **Design rule:** `high` = route to a human reviewer, **never auto-reject** a provider.

## Model

Trained on the Kaggle *Healthcare Provider Fraud Detection* dataset (5,410 providers, 9.4% labeled
fraud). Provider-level features (claim volume, unique patients, reimbursement per patient, inpatient
share, …) → logistic regression.

- **ROC AUC 0.95**, PR AUC 0.71, precision@top-50 ≈ 82%.
- We ship only the model's **coefficients + scaler params** as JSON. The backend scores in pure
  Python (dot product + sigmoid) — no scikit-learn, no numpy, no raw data in production.

## Architecture

```
public/         static dashboard (HTML/CSS/JS)
  index.html · styles.css · app.js
api/
  index.py      FastAPI app -> Vercel Python Function at /api/*
  data/
    model.json            logreg coefficients + scaler + tier thresholds + metrics  (~1.5 KB)
    test_providers.json   held-out providers (features + actual label) for the demo  (~134 KB)
ml/
  build_app_data.py   builds provider features, trains the model, exports the JSONs above
eda.ipynb       the workshop notebook (data download, EDA, feature engineering, model)
vercel.json     routing + which files ship in the function bundle
```

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | status + whether the Anthropic key is set |
| GET | `/api/meta` | feature list, tier thresholds, model metrics |
| GET | `/api/providers` | held-out providers scored (predicted vs actual) |
| POST | `/api/score` | score one provider live: probability + drivers + Claude reasoning |

## Run locally

```bash
# 1. (notebook only) download the data + retrain/export the artifacts
pip install -r requirements.txt numpy pandas scikit-learn kagglehub
python ml/build_app_data.py        # reads data/, writes api/data/*.json

# 2. (optional) live Claude reasoning
cp .env.example .env               # paste your key into ANTHROPIC_API_KEY

# 3. backend  (terminal A)
uvicorn api.index:app --reload --port 8000

# 4. frontend (terminal B)
cd public && python -m http.server 8080
# open http://localhost:8080  — the JS auto-points at the :8000 API in local mode
```

Without a key the app still runs end to end using a templated fallback (the AI pill shows
"Template mode"). The data download + model training happen in the notebook / `ml/build_app_data.py`;
production never touches scikit-learn or the raw CSVs.

## Test data

`api/data/test_providers.json` is the held-out test set (every fraud provider + a sample of clean
ones), shown in the dashboard with predicted score vs **actual** label so you can see the model
working. `ml/build_app_data.py` also writes the full held-out set to `test_providers.csv` for manual
testing (git-ignored).

## Deploy to Vercel

```bash
npx vercel            # first run: link/create the project, deploys a preview
npx vercel env add ANTHROPIC_API_KEY    # optional: enables live Claude reasoning
npx vercel --prod     # promote to production
```

Or connect the GitHub repo in the Vercel dashboard and set `ANTHROPIC_API_KEY` under
Settings → Environment Variables. Verify:

```bash
curl https://<your-app>.vercel.app/api/health
```
