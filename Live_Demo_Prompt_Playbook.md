# Live Demo Prompt Playbook
### Build & ship an Expense Anomaly Detection app with Claude Code — Vercel, end to end

Every prompt is written in the **CRAFT** structure you teach (Context, Role, Action, Format, Target outcome), in English, ready to paste into Claude Code one at a time. The prompts double as a live demonstration of the prompting technique.

**Final stack (no Docker):**
Jupyter notebook (VS Code) for the data-science work → scikit-learn detectors → Anthropic API for reasoning → FastAPI backend as **Vercel Python Functions** → static HTML/CSS/JS frontend styled like the slides → deployed to **Vercel**, free. GitHub for the repo, **Vercel MCP** for live deploy-log debugging.

---

## 1. What to prepare before the talk

| # | Item | Notes |
|---|---|---|
| 1 | **Claude Code** installed + logged in | Pro or Max plan. Install: `curl -fsSL https://claude.ai/install.sh \| bash`, then `claude` in the project folder. |
| 2 | **VS Code** + Python + Jupyter extensions | So the notebook runs interactively on screen. |
| 3 | **Python 3.12** | Matches Vercel's runtime; avoids surprises at deploy. |
| 4 | **Node.js 18+** | For the `vercel` CLI. |
| 5 | **GitHub account** + `git` configured | `gh auth login` or git credentials cached, so pushing doesn't stall. |
| 6 | **Vercel account** + CLI | `npm i -g vercel`, then `vercel login`. |
| 7 | **Anthropic API key** | **The one secret you must prepare.** Get it from console.anthropic.com. It powers the reasoning layer (the app calls the API; this is separate from your Claude Code subscription). Budget a few dollars; use the Haiku model to keep cost tiny. Keep it in a local `.env` and set it in Vercel later. **Never commit it.** |
| 8 | **Vercel MCP connected** in Claude Code | `claude mcp add --transport http vercel https://mcp.vercel.com` then `/mcp` to authorize. |
| 9 | **Dataset downloaded** into `data/` | USDA Purchase Card Report (data.gov, CC0) or Open Data DC "Purchase Card Transactions". Public — no key. |
| 10 | **Fallback branch** | A known-good finished build pushed to a `backup` branch you can `git checkout` if live coding stalls. |

> On API keys: you need **only the Anthropic key** as a manual secret. GitHub and Vercel both authenticate via OAuth login (no key to paste). The dataset is public.

---

## 2. Connectors & MCP — what connects to what

You asked whether to connect a GitHub connector and/or the Vercel MCP. Here's the clean answer:

- **GitHub → just use git.** Claude Code runs `git` and `gh` directly in the terminal, so it commits and pushes without any extra connector. That push is also what triggers Vercel's auto-deploy. You don't need a separate GitHub MCP for this demo; plain git is faster and less likely to break on stage.
- **Vercel → connect the Vercel MCP.** The official hosted server at `https://mcp.vercel.com` is **read-only** but extremely useful live: it lets Claude **search Vercel docs** and **pull deployment logs** so that when a build fails, Claude reads the actual error and fixes it in front of the room. This is your Point 4 (MCP) and Point 5 (build) merging into one moment.
- **The actual deploy** happens via the `vercel` CLI or the GitHub→Vercel connection — not via the MCP (the official MCP can't create deployments). So: git push to deploy; Vercel MCP to debug.

One line to connect it (do this before the talk):
```
claude mcp add --transport http vercel https://mcp.vercel.com
```
Then inside Claude Code type `/mcp` and approve the OAuth screen.

---

## 3. 50-minute time plan

| Block | Prompts | Min | Pre-bake to save time |
|---|---|---|---|
| Context (CLAUDE.md) | 0 | 4 | Have the CLAUDE.md text ready to paste |
| Notebook EDA | 1 (+2) | 10 | **Pre-run the notebook** so charts show instantly; re-run 1–2 cells live |
| Detectors | 3 | 9 | — |
| Reasoning layer | 4 | 6 | Have the API key already in `.env` |
| Export model | 5 | 2 | — |
| FastAPI backend | 6 | 6 | — |
| Frontend | 7 | 8 | — |
| Deploy to Vercel | 8 | 5 | Vercel CLI already logged in |

**Minimum viable path if you fall behind:** 0 → 1 → 3 → 6 → 7 → 8. Skip scenario injection (2), the reasoning layer (4), and demo on raw detectors.

**Biggest time-saver:** pre-run the notebook before going on stage. A data-science audience wants to *see* the EDA charts and the detector logic — not wait for `pip install` and a full training run. Re-run one or two cells live to prove it's real, and spend the saved minutes on the detectors and the deploy.

---

## 4. The build prompts

### Prompt 0 — Project context (write `CLAUDE.md` once)
> Teaching beat: "The highest-leverage prompt is the one you write once."

```
Context: I'm building a live demo for a data-science meetup: an app that detects anomalies in
corporate expense reimbursements (transport, parking, business-travel tickets). Data is
multi-tenant B2B (many companies, many employees). I'll build it live, so make small changes and
explain each in one sentence before doing it. Target deploy: Vercel (static frontend + FastAPI as
Python Functions). No Docker.

Role: Act as a senior full-stack engineer who also knows applied ML and clean visual design.

Action: Create the scaffold and a CLAUDE.md capturing all context so I never repeat it:
  /ml    -> eda.ipynb (Jupyter notebook), detectors.py, reasoning.py, export_model.py
  /api   -> index.py (FastAPI app named `app`), model/  (holds the exported .joblib)
  /web   -> index.html, styles.css, app.js
  /data  -> the Government Purchase Card CSV (already present)
  requirements.txt, vercel.json, .gitignore (ignore .env and data/)
In CLAUDE.md record:
  - Schema we standardize to: transaction_id, company_id, employee_id, vendor, amount,
    transaction_date, submission_date, category, description.
  - Risk taxonomy: each transaction gets high/medium/low/none for duplicate, amount, vendor, date
    + an overall summary. HARD RULE: high == send to human review, NEVER auto-reject.
  - Stats rule: segment per (company_id, category); use robust stats (median/MAD, quantiles),
    never raw z-score on mixed categories.
  - Design tokens for the frontend: purple #6320EE, bright #8A5BFF, ink #0D0820, paper #FFFFFF,
    soft #EFEAFF, gray #67617D; fonts Plus Jakarta Sans (display), Inter (body), JetBrains Mono
    (mono); brand mark = a six-point star; risk colors high #FF5470, medium #FF9F1C, low #6320EE,
    none #2BB673. No emojis anywhere; use inline SVG line icons.

Format: Show the file tree, then the full CLAUDE.md, then one line on what's next.

Target outcome: a scaffold and a CLAUDE.md complete enough that I never re-explain schema, rules,
or design today.
```

### Prompt 1 — Notebook EDA (runs in VS Code)
> Teaching beat: "Before any model — EDA. This is where we find the bug."

```
Context: /data has a Government Purchase Card transactions CSV (public, CC0): vendor, transaction
amount, transaction date, merchant category (MCC), and an agency/department field. I'll treat each
agency as a tenant (company_id) to simulate multi-tenant B2B.

Role: You are a data scientist doing first-pass EDA in a Jupyter notebook I'll run in VS Code.

Action: Create /ml/eda.ipynb with clearly-titled cells that:
  1. Load the CSV and standardize columns to our schema (agency -> company_id, MCC -> category,
     post date -> submission_date; synthesize employee_id and transaction_id if absent).
  2. Show: row count, tenants, categories, amount distribution OVERALL and PER category, and the
     collision rate of the naive duplicate key (employee_id, vendor, amount, transaction_date).
  3. Plot the amount distribution (log scale) and per-category boxplots so the skew is obvious.
  4. End with a markdown cell: "Why naive rules fail" — (a) one global amount threshold is wrong
     because categories differ by orders of magnitude; (b) recurring same-amount expenses look
     like duplicates if we key on amount instead of exact date.

Format: A runnable .ipynb with markdown headers between cells and 2-3 inline charts. Keep imports
in the first cell.

Target outcome: a notebook I can run top-to-bottom in VS Code that visually justifies category-
segmented robust stats and an exact-date duplicate rule.
```

### Prompt 2 — Inject the two failure scenarios (optional, high-impact)
```
Context: Real data rarely contains the exact teaching case. Plant the two pain points from
production: (1) daily parking wrongly flagged as duplicate, (2) cold-start — an employee's first
business-travel claim (~250k) flagged high because their history is ~25k parking.

Role: You are adding a small, clearly-labeled synthetic supplement.

Action: In the notebook, append rows with a source='scenario' column:
  - 20 daily parking entries for one employee: same vendor, ~25k amount, DIFFERENT transaction_date
    each working day -> RECURRING, not duplicate.
  - 1 true duplicate: identical (vendor, amount, transaction_date) submitted twice (two
    submission_dates).
  - 1 employee with ~25k parking history, then a single 250k "Grab to client meeting".

Format: Show a 5-row preview of each scenario and note which detector it exercises.

Target outcome: data that lets me show "naive rule fails -> fixed rule passes" on stage.
```

### Prompt 3 — The detectors
> Teaching beat: "This engineering matters more than the model. Watch duplicate and cold-start get fixed by design."

```
Context: Build the four detectors per the risk taxonomy in CLAUDE.md. The point is to get parking
and cold-start right.

Role: You are an applied ML engineer who favors simple, explainable, CPU-only methods.

Action: In /ml/detectors.py implement, each returning a risk level + numeric evidence:
  1. DUPLICATE: exact match on (employee_id, vendor, amount, transaction_date) -> high. If
     (employee_id, vendor, amount) recurs across MANY DIFFERENT dates with regular cadence ->
     classify RECURRING and downgrade to none. Use submission_date to tell a true re-submission
     from a recurring expense.
  2. AMOUNT: segment by (company_id, category); use median + MAD and P95/P99, never z-score on
     mixed categories. Hierarchical backoff for sparse history: if (employee, category) has few
     samples, back off to company+category, then global+category; widen the band and lower
     confidence when samples are few, so a first business-trip is judged against peers, not the
     employee's parking history.
  3. VENDOR: flag brand-new vendor for the company, rare vendors, and fuzzy near-duplicate vendor
     names (typo-squatting) with rapidfuzz.
  4. DATE: weekend/holiday submission, large transaction_date-to-submission_date gap, future
     dates, end-of-period spikes.
  Add an IsolationForest over [amount-by-category z, vendor rarity, date features] for a
  multivariate "unusual transaction" signal. Reminder: high == review, never auto-reject.

Format: One module with detect(transaction, history) -> dict, plus a test that runs the scenario
rows and prints results — verify parking = none and the 250k trip = medium (not high).

Target outcome: detectors that pass the scenario tests live.
```

### Prompt 4 — Claude reasoning layer (mirrors your Postgres schema)
> Teaching beat: "Stats find it; Claude explains it. This is your `amount_reasoning` / `summary` columns, built live."

```
Context: Our production table stores a short reason per flag (amount_reasoning, vendor_reasoning,
duplicate_reasoning), an overall summary, and token/cost metadata. The demo should produce the same.

Role: You are adding the Anthropic API as a reasoning layer on top of deterministic detectors.

Action: In /ml/reasoning.py, take a transaction + detector evidence and call the Anthropic API
(model claude-haiku for speed/cost) to return:
  - a one-sentence reason per triggered flag, for a finance reviewer,
  - a 2-sentence summary with a recommended action (approve / review / request receipt),
  - llm_model, input/output tokens, and a cost estimate.
Read the key from the ANTHROPIC_API_KEY env var; never hardcode it. If the key is missing, fall
back to a templated reason so the demo still runs.

Format: reason(transaction, evidence) -> dict matching our column names. Run it on the 250k case
so the reason explains WHY it's only medium (sparse history + valid business description).

Target outcome: explainable output that looks like our real inference table, with a no-key fallback.
```

### Prompt 5 — Export the model for deploy (the "move the model" step)
> Teaching beat: "The notebook is for exploring. We ship one small artifact, not the notebook."

```
Context: The backend must load a small, fast artifact at startup — not retrain. The big CSV and the
notebook must NOT ship to Vercel (bundle-size limit).

Role: You are preparing the trained pipeline for serverless deployment.

Action: Create /ml/export_model.py that:
  1. Rebuilds the fitted detectors/IsolationForest + any per-(company,category) stats tables from
     the standardized data.
  2. Serializes everything the runtime needs into a single small file at /api/model/
     expense_detector.joblib (just stats tables + the IsolationForest; no raw data).
  3. Prints the file size and a one-line sanity check that it loads and scores one transaction.
Add a notebook cell at the end of eda.ipynb that simply calls this script, so "train -> export" is
one click.

Format: the script + the new notebook cell + the printed size.

Target outcome: a small expense_detector.joblib in /api/model/ that the backend can import directly.
```

### Prompt 6 — FastAPI backend (Vercel-ready)
> Teaching beat: "One file, an ASGI app named `app` — that's all Vercel needs."

```
Context: Deploy as Vercel Python Functions, so the backend must expose a FastAPI instance named
`app` at /api/index.py and stay small.

Role: You are a backend engineer targeting Vercel's serverless Python runtime.

Action: In /api/index.py build `app` (FastAPI) that:
  - loads /api/model/expense_detector.joblib once at import (cheap cold start),
  - GET /api/health -> status,
  - GET /api/transactions -> a sample of transactions with computed risk levels + reasoning
    (precompute a small sample at import; don't read the big CSV at request time),
  - POST /api/analyze -> one transaction JSON in, risk levels + reasoning out (live),
  - permissive CORS for the demo.
Write requirements.txt pinned to the minimum (fastapi, scikit-learn, rapidfuzz, anthropic, numpy).
Avoid pandas at runtime if you can, to keep the bundle small.

Format: api/index.py, requirements.txt, and a uvicorn command + curl to test /api/analyze locally.

Target outcome: a backend that runs locally now and deploys to Vercel unchanged.
```

### Prompt 7 — Frontend dashboard (styled like the slides)
```
Context: Build the dashboard in /web with plain HTML/CSS/JS — no framework — reusing the design
tokens in CLAUDE.md so it matches my slides.

Role: You are a product designer-developer with a clean, modern eye. No emojis; inline SVG line
icons; six-point star as the brand mark.

Action: Build /web/index.html + styles.css + app.js:
  - Header with the six-point star + "Expense Anomaly Detection".
  - Table from GET /api/transactions: vendor, amount, date, employee, and four small risk badges
    (duplicate/amount/vendor/date) colored by level (high #FF5470, medium #FF9F1C, low #6320EE,
    none #2BB673).
  - Click a row -> detail panel with Claude's reason per flag + the summary + recommended action.
  - A "Score a transaction" form -> POST /api/analyze -> live result.
  - Filters by risk level and company. Plus Jakarta Sans headings, Inter body, JetBrains Mono for
    amounts/IDs. White surface, purple accents, soft shadows, rounded corners — like the slides.

Format: three files + one line on running frontend and backend together locally.

Target outcome: a dashboard a finance reviewer would want to use, on-brand with the deck.
```

### Prompt 8 — Deploy to Vercel (the finale)
> Teaching beat: "Idea to a live public URL — frontend and FastAPI in one Vercel project, free."

```
Context: Deploy to Vercel for free: static /web frontend + FastAPI in /api as Python Functions.
The Anthropic key must be a Vercel env var, not in the repo. The Vercel MCP is connected, so use
it to read build logs if anything fails.

Role: You are deploying to Vercel's serverless Python runtime.

Action:
  1. Write vercel.json: serve /web statically, route /api/* to the FastAPI function.
  2. Add excludeFiles so data/**, **/*.ipynb, /ml/**, tests, and charts are NOT bundled — ship only
     /api code and /api/model/expense_detector.joblib, to stay under the bundle-size limit.
  3. Give exact steps: git init, commit, push to GitHub; then `vercel` to deploy (or import the repo
     in the Vercel dashboard). Set ANTHROPIC_API_KEY in Project Settings -> Environment Variables.
  4. After deploy, curl /api/health, then open the dashboard URL.
  5. If the build fails, use the Vercel MCP to fetch the logs, explain the error, and fix it.

Format: vercel.json, the excludeFiles block, and a numbered deploy checklist.

Target outcome: a live https://...vercel.app serving the dashboard with a working /api/analyze.
```

### Emergency / debugging prompts
```
The Vercel build failed with a bundle-size error. Use the Vercel MCP to read the logs, then trim
requirements.txt to the minimum, move data and notebooks out of the bundle, and fix excludeFiles so
only /api code and the .joblib ship. Tell me what you removed.
```
```
CORS is blocking the frontend on the Vercel domain. Fix the FastAPI CORS config and confirm with a
curl preflight.
```
```
The Anthropic call is slow on stage. Add a timeout and fall back to the templated reasoning so the
table renders instantly, then retry reasoning in the background.
```
```
Cold start is too slow. Precompute the /api/transactions sample results into a static JSON the
frontend reads directly, and keep /api/analyze only for the live single-transaction demo.
```

---

## 5. Quick live demos for Points 2–4 (the short "show, don't tell" moments)

These are tiny — 1 to 2 minutes each — to run during the concept slides so the audience sees the idea before the big build.

### Point 2 — Prompting (CRAFT), in Claude Chat
Show the two side by side. Type the vague one, then the CRAFT one, and let the quality gap speak.

Vague:
```
analyze this expense data and tell me about fraud
```
CRAFT:
```
Context: a CSV of corporate expense reimbursements, mostly small parking claims with a few larger
travel claims; heavily right-skewed, multi-tenant.
Role: you are a senior data scientist.
Action: 1) profile the data 2) propose 3 anomaly checks (duplicate, unusual amount, unusual vendor)
3) call out why a single global threshold would misfire here.
Format: markdown with a short rationale per check and runnable Python; use median/MAD, not z-score.
Target outcome: a plan I could implement on CPU today.
```

### Point 3 — Coworker (Artifact), in Claude Chat
Build something visual instantly to show "Claude acts, not just answers":
```
Context: I want a quick interactive artifact for a talk.
Role: you are a frontend developer.
Action: build a small interactive artifact: paste-in expense rows (vendor, amount, date), and it
flags exact-date duplicates and amounts above the category's P95, showing a colored risk badge per
row.
Format: a single self-contained HTML artifact, no backend, clean and modern.
Target outcome: something I can demo live in 30 seconds.
```
(If you have the desktop app, an alternative is a Cowork task: "organize this messy folder of
receipts into a summary table" — but the Artifact above is the safest live bet.)

### Point 4 — MCP, live
The cleanest live MCP moment is the one you're using anyway. After connecting the Vercel MCP, ask:
```
Using the Vercel MCP, list my recent deployments and, for the most recent one, summarize whether
the build succeeded and surface any warnings from the logs.
```
This shows Claude calling a real external system through one open standard — then you note the same
mechanism connects Google Sheets, Slack, Postgres, etc. (If you'd rather demo data, connect Google
Sheets and ask Claude to read a sheet of sample expenses and flag the outliers.)

---

## 6. Running the notebook in VS Code (for the audience)
1. Open the project folder in VS Code.
2. Open `ml/eda.ipynb`. Top-right, **Select Kernel** -> your Python 3.12 environment.
3. **Run All** to pre-bake before the talk; live, just re-run a couple of cells so they see it's real.
4. The last cell calls `export_model.py`, writing `api/model/expense_detector.joblib` — the artifact
   the backend ships. That is the "move the model to deploy" step, in one click.

---

## 7. One thing to say out loud
When the 250k business-travel case comes back as **medium with a clear reason** instead of **high
auto-reject**, pause on it. EDA found the skew, category-segmented robust stats + hierarchical
backoff fixed the cold-start, and Claude's reasoning turned a number into a decision a human can
trust. That is the difference between a model and a product.
