---
title: Off the Transcript
emoji: 🎓
colorFrom: green
colorTo: gray
sdk: docker
app_port: 7860
pinned: false
---

# off the transcript.

> **There's more to a student than their grades.**

An end-to-end student mental health data science study and **non-clinical 3-zone ML simulation** built with a separated **NiceGUI** frontend and **FastAPI** REST backend. It is intentionally **not** a clinical diagnostic or administrative triage tool.

> **Research scope:** End-to-end analysis in `notebooks/00_data_preparation.ipynb` through `notebooks/05_student_clustering.ipynb` spans `4,464` survey records (`3,571` training / `893` untouched holdout). The web application serves verified aggregate exports (`app/backend/data/eda_aggregates.json` and `app/backend/data/model_observatory.json`) alongside an interactive **Screening Lab** powered by the frozen, uncalibrated Random Forest estimator (`models/frozen_rf_pipeline.joblib`, `clinical_diagnosis: false`).

## Project layout

```text
requirements.txt                    # Shared dependencies for app, tests, and notebooks
data/
├── raw/
│   └── Student_Depression_Dataset.csv
└── processed/
    ├── student_depression_train.csv
    ├── student_depression_test.csv
    ├── frozen_oof_predictions.npz
    └── student_depression_split_manifest.json
models/
└── frozen_rf_pipeline.joblib       # Frozen Random Forest preprocessing + estimator pipeline
notebooks/
├── 00_data_preparation.ipynb                 # Data audit, leakage exclusions & 80/20 split
├── 01_eda.ipynb                              # Train-only EDA, GLM odds ratios, Holm LRTs
├── 02_baseline_benchmarking.ipynb            # 8-model CV benchmark & learning-curve audit
├── 03_model_tuning_and_evaluation.ipynb      # 5x3 nested CV, score bands & one-time holdout
├── 04_explainability_and_error_analysis.ipynb # Permutation importance, TreeSHAP & error audit
└── 05_student_clustering.ipynb               # 9 clustering benchmarks & K=3 archetypes
src/
└── utils.py                        # Leakage-safe pipelines, explainability & clustering helpers
tests/
├── conftest.py
├── test_backend_api.py             # API contracts, aggregate exports & currency-to-BDT conversion
├── test_frontend_charts.py         # Plotly & ECharts builders against verified JSON exports
├── test_frontend_v2.py             # Design tokens, routes, boundary formatting, validation & PDF
└── test_utils.py                   # Split integrity, pipeline fit, metrics & clustering tests
app/
├── backend/
│   ├── data/                       # Verified aggregate exports + fallback demo fixtures
│   ├── currency.py                 # Deterministic reference FX conversion to BDT
│   ├── data_access.py              # ResearchDataAccess over aggregate JSONs & frozen model
│   ├── main.py                     # FastAPI service & OpenAPI docs
│   └── schemas.py                  # Pydantic v2 request/response models
├── frontend/
│   ├── assets/fonts/               # Self-hosted Instrument Serif, DM Sans & JetBrains Mono
│   ├── components/                 # Reusable cards, notices & 3-zone score spectrum
│   ├── content/strings.py          # Centralized English UI copy & non-causal overrides
│   ├── layouts/app_shell.py        # Responsive sidebar/drawer shell & keyboard landmarks
│   ├── pages/                      # 7 canonical pages (overview .. methodology)
│   ├── api.py                      # Async HTTPX client with bounded inference timeout
│   ├── charts.py                   # Plotly & ECharts builders
│   ├── config.py                   # Palette tokens, routes, currency list & predictor metadata
│   ├── main.py                     # NiceGUI multipage entrypoint + alias routes
│   ├── report_pdf.py               # Ephemeral 1-page A4 simulation summary PDF generator
│   └── theme.py                    # Editorial styling, Quasar overrides & responsive CSS grids
├── compose.yaml
├── Dockerfile.api
└── Dockerfile.web
.env.example                        # Root environment template (API_TIMEOUT_SECONDS=15)
```

## Canonical pages

| Route | Aliases | Purpose |
| --- | --- | --- |
| `/` | — | **Overview**: project motivation, context-gradient preview, KPI row, and non-clinical scope notice. |
| `/screening` | `/playground` | **Screening Lab**: manual **Single Entry** form (with currency selector converted server-side to BDT, 3-zone spectrum `<0.20` / `0.20 to <0.35` / `>=0.35`, holdout caveats, and optional in-memory **1-page PDF report** export), **Scenario Comparison** (default `IDR`), and **How It Works**. |
| `/explore` | — | **Data Explorer**: dataset summary, univariate distributions with 95% Wilson CIs, 2-way interactions, and `K=3` student archetypes. |
| `/findings` | `/between-the-lines` | **Research Findings**: multivariate findings (`Finding 01–03`), HC3 adjusted odds ratios, Holm interaction LRTs, and expandable aggregate tables. |
| `/observatory` | — | **Model Observatory**: 8-model CV benchmark, nested CV & learning curves, holdout metrics (`ROC-AUC 0.7346`, `PR-AUC 0.4795`, `Brier 0.1715`), TreeSHAP & permutation importance. |
| `/responsible-ai` | — | **Responsible AI**: target leakage exclusion (`Health_condition`, `Home_division`), low-sensitivity subgroup blind spots, observational limits, and zero-persistence privacy rules. |
| `/methodology` | `/under-the-hood` | **Methodology**: 7-stage research pipeline diagram, 6-layer service architecture, and artifact provenance. |

## REST API

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Service health and research status |
| `GET` | `/api/analytics/status` | Aggregate-export connection state |
| `GET` | `/api/analytics/overview` | Dataset overview, univariate CIs, and 2-way interactions |
| `GET` | `/api/analytics/findings` | Research findings, HC3 GLM odds ratios, interaction LRTs, and clusters |
| `GET` | `/api/demo/profiles` | Synthetic reference profiles (used as comparison baseline defaults) |
| `GET` | `/api/demo/currencies` | Supported input currencies (`BDT`, `IDR`, `USD`, `EUR`, `GBP`, `MYR`, `SGD`, `INR`) and reference FX rates |
| `POST` | `/api/demo/inference` | Converts living cost to BDT, evaluates the 10 baseline predictors against `models/frozen_rf_pipeline.joblib`, and returns an uncalibrated 3-zone score + caveats |
| `GET` | `/api/models/metadata` | Model version, holdout metrics, reference binary cutoff (`0.29`), and 3-zone holdout bands |
| `GET` | `/api/models/experiments` | Benchmark comparisons, learning curves, TreeSHAP, subgroup audits, and clustering results |

The frontend communicates strictly via async HTTPX calls to FastAPI and never accesses datasets or model weights directly.

## Run locally (Windows PowerShell)

From the repository root, create a virtual environment and install dependencies:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env  # only if .env does not already exist
```

Start the FastAPI backend in Terminal 1:

```powershell
.venv\Scripts\python.exe -m uvicorn backend.main:app --app-dir app --host 127.0.0.1 --port 8000
```

Start the NiceGUI frontend in Terminal 2:

```powershell
$env:PYTHONPATH="app"
$env:WEB_HOST="127.0.0.1"
$env:WEB_PORT="8080"
$env:API_BASE_URL="http://127.0.0.1:8000"
.venv\Scripts\python.exe -m frontend.main
```

Open <http://127.0.0.1:8080> in your browser. Interactive FastAPI OpenAPI docs are at <http://127.0.0.1:8000/docs>. Note that cold-start inference lazily loads `models/frozen_rf_pipeline.joblib` (~4–9s on first call, covered by `API_TIMEOUT_SECONDS=15`).

## Run with Docker Compose

```bash
docker compose --env-file .env -f app/compose.yaml up --build
```

The frontend is served at <http://localhost:8080> and the API at <http://localhost:8000>. Both services load configuration from the root `.env` file, and `app/Dockerfile.api` copies `models/frozen_rf_pipeline.joblib` into `/srv/models/frozen_rf_pipeline.joblib`.

## Deploy to Hugging Face Spaces (Free Docker Space)

This repository includes a Hugging Face Spaces YAML header (`sdk: docker`, `app_port: 7860`), root [Dockerfile](Dockerfile), [requirements-app.txt](requirements-app.txt), and [app/start_hf.py](app/start_hf.py) single-container launcher:

1. Create a new Space on <https://huggingface.co/new-space> and choose **Docker** (`Blank`).
2. Add the Space Git remote and push `main`:
   ```bash
   git remote add space https://huggingface.co/spaces/<your-hf-username>/<space-name>
   git push space main
   ```
3. Hugging Face Spaces builds the root `Dockerfile` automatically on **CPU Basic (free, 16 GB RAM)** and serves the NiceGUI + FastAPI app on port `7860`.

## Data governance & Responsible AI

1. **Train/holdout isolation:** Holdout rows (`n=893`) are excluded from exploratory charts, statistical tests, and unsupervised clustering.
2. **Non-clinical framing:** Probabilistic 3-zone scores (`Lower < 0.20`, `Gray 0.20 to < 0.35`, `Elevated >= 0.35`) are uncalibrated research estimates (`45.5%` training label overlap on identical socio-demographic profiles), never medical diagnoses.
3. **Subgroup sensitivity disclosure:** Simulations for `In a Relationship` (`6.1%` holdout recall at `0.29`) and `Complicated` (`n=165` train) always surface verified blind-spot callouts beside the score.
4. **Zero persistence:** Screening Lab inputs and optional PDF header fields remain strictly ephemeral in session memory and are never logged or stored.

## Running tests

```powershell
.venv\Scripts\python.exe -B -m pytest -v -p no:cacheprovider
```
