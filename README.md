# off the transcript.

> **There's more to a student than their grades.**

An end-to-end student mental health data science study and **non-clinical 3-zone ML simulation** built with a decoupled **React 19 + TypeScript + Vite** frontend (`app/web/`) and **FastAPI** REST inference service (`app/backend/`). It is intentionally **not** a clinical diagnostic or administrative triage tool.

> **Research scope:** End-to-end analysis in `notebooks/00_data_preparation.ipynb` through `notebooks/05_student_clustering.ipynb` spans `4,464` survey records (`3,571` training / `893` untouched holdout). Static research views read directly from verified aggregate exports (`app/backend/data/eda_aggregates.json` and `app/backend/data/model_observatory.json`), while the **Screening Lab** connects on demand to the frozen, uncalibrated Random Forest estimator (`models/frozen_rf_pipeline.joblib`, `clinical_diagnosis: false`).

## Interface preview

| Overview (Dark Theme) | Screening Lab (Live Inference) |
| --- | --- |
| ![Overview](assets/screenshots/overview-dark.png) | ![Screening Lab](assets/screenshots/screening-lab.png) |

| Data Atlas & Archetypes | Model Observatory (Light Theme) |
| --- | --- |
| ![Data Atlas](assets/screenshots/data-atlas.png) | ![Model Observatory](assets/screenshots/observatory-light.png) |

## Project layout

```text
requirements.txt                    # Full dev dependencies (API, notebooks, tests)
requirements-api.txt                # Lean runtime dependencies for FastAPI API container
assets/
└── screenshots/                    # Web interface preview screenshots for README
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
├── test_backend_api.py             # API contracts, aggregate exports, currency-to-BDT & inference
└── test_utils.py                   # Split integrity, pipeline fit, metrics & clustering tests
app/
├── backend/
│   ├── data/                       # Verified aggregate JSON exports + fallback demo fixtures
│   ├── currency.py                 # Deterministic reference FX conversion to BDT
│   ├── data_access.py              # ResearchDataAccess over aggregate JSONs & frozen model
│   ├── main.py                     # FastAPI service, CORS config & OpenAPI docs
│   └── schemas.py                  # Pydantic v2 request/response models
├── web/
│   ├── public/fonts/               # Self-hosted Plus Jakarta Sans, Inter & JetBrains Mono
│   ├── src/components/             # Layout shell, CollapsibleSection & Recharts visualizations
│   ├── src/context/                # Engine wakeup polling, EN/ID language & light/dark theme
│   ├── src/lib/                    # API client, scoring policy, client-side 1-page PDF generator
│   ├── src/pages/                  # Overview (/), Screening Lab (/lab), Data Atlas (/explorer), Observatory (/observatory)
│   ├── .env.example                # Frontend Vite configuration template
│   └── package.json                # React 19, Vite 6, Tailwind CSS v4, Recharts & jsPDF
├── compose.yaml                    # Docker Compose for FastAPI API service
└── Dockerfile.api                  # Lightweight API image for local Docker or Render
.env.example                        # Backend environment template
```

## Frontend views

| Route | Legacy Redirects | Purpose |
| --- | --- | --- |
| `/` | `/findings`, `/between-the-lines` | **Overview**: project thesis, social-strata context gradient, KPI summary, and interactive empirical findings (`Cramér's V`, `Holm LRT`, `HC3 ORs`). |
| `/lab` | `/screening`, `/playground` | **Screening Lab**: manual **Single Entry** form (multi-currency selector converted server-side to BDT, 3-zone spectrum `<0.20` / `0.20 to <0.35` / `>=0.35`, holdout caveats, and client-side **1-page PDF report** export), **Scenario Comparison** (default `IDR`), and **How It Works**. |
| `/explorer` | `/explore` | **Data Atlas**: 7 univariate distributions with `95% Wilson CIs`, 2-way interaction heatmaps, `K=3` student archetypes, and 9 clustering method benchmarks. |
| `/observatory` | `/responsible-ai`, `/methodology`, `/under-the-hood` | **Observatory**: 8-model CV benchmark, nested CV, learning curves, TreeSHAP/permutation importance, target leakage exclusion, subgroup blind spots, and reproducible architecture. |

## REST API

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Service health and research status |
| `GET` | `/api/analytics/status` | Aggregate-export connection state |
| `GET` | `/api/analytics/overview` | Dataset overview, univariate CIs, and 2-way interactions |
| `GET` | `/api/analytics/findings` | Research findings, HC3 GLM odds ratios, interaction LRTs, and clusters |
| `GET` | `/api/demo/profiles` | Synthetic reference profiles (used for backend verification) |
| `GET` | `/api/demo/currencies` | Supported input currencies (`BDT`, `IDR`, `USD`, `EUR`, `GBP`, `MYR`, `SGD`, `INR`) and reference FX rates |
| `POST` | `/api/demo/inference` | Converts living cost to BDT, evaluates the 10 baseline predictors against `models/frozen_rf_pipeline.joblib`, and returns an uncalibrated 3-zone score + caveats |
| `GET` | `/api/models/metadata` | Model version, holdout metrics, reference binary cutoff (`0.29`), and 3-zone holdout bands |
| `GET` | `/api/models/experiments` | Benchmark comparisons, learning curves, TreeSHAP, subgroup audits, and clustering results |

## Run locally (Windows PowerShell)

### 1. Python environment & FastAPI backend

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env  # only if .env does not already exist

.venv\Scripts\python.exe -m uvicorn backend.main:app --app-dir app --host 127.0.0.1 --port 8000
```

Interactive OpenAPI documentation is served at <http://127.0.0.1:8000/docs>.

### 2. React + Vite frontend

```powershell
cd app\web
Copy-Item .env.example .env  # only if .env does not already exist
npm install
npm run dev
```

Open <http://127.0.0.1:5173> in your browser. All static research visualizations load immediately from verified aggregate JSON exports, and **Connect ML Engine** wakes/connects to the FastAPI scoring service on demand.

## Run API with Docker

```bash
docker compose --env-file .env -f app/compose.yaml up --build
```

For split static/API deployment:
- **Frontend (`app/web/`)**: build static bundle with `npm run build` (`dist/`) for Cloudflare Pages or static edge hosting (`VITE_API_BASE_URL` pointing to the deployed API).
- **Backend (`app/Dockerfile.api`)**: deploy using `requirements-api.txt` and `models/frozen_rf_pipeline.joblib` (with `CORS_ALLOW_ORIGINS` set to your frontend origin).

## Data governance & Responsible AI

1. **Train/holdout isolation:** Holdout rows (`n=893`) are excluded from exploratory charts, statistical tests, and unsupervised clustering.
2. **Non-clinical framing:** Probabilistic 3-zone scores (`Lower < 0.20`, `Gray 0.20 to < 0.35`, `Elevated >= 0.35`) are uncalibrated research estimates (`45.5%` training label overlap on identical socio-demographic profiles), never medical diagnoses.
3. **Subgroup sensitivity disclosure:** Simulations for `In a Relationship` (`6.1%` holdout recall at `0.29`) and `Complicated` (`n=165` train) always surface verified blind-spot callouts beside the score.
4. **Zero persistence:** Screening Lab inputs and optional PDF header fields remain strictly ephemeral in session memory and are never logged or stored server-side.

## Running tests & frontend build

```powershell
.venv\Scripts\python.exe -B -m pytest -v -p no:cacheprovider
npm run build --prefix app/web
```
