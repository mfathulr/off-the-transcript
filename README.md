# Off the Transcript

An educational student mental health research demonstration and **non-clinical 3-zone probabilistic triage demo**. The application is a separate NiceGUI web service and FastAPI REST service. It is intentionally **not** a clinical diagnosis tool.

> **Research status:** Notebook analysis (`notebooks/00_data_preparation.ipynb` through `notebooks/05_student_clustering.ipynb`) is complete for the available survey dataset (`n=4,464` rows; `3,571` train / `893` untouched holdout). The web app serves aggregate research findings (`app/backend/data/eda_aggregates.json` and `app/backend/data/model_observatory.json`) alongside a **3-zone probabilistic screening playground** (`Lower < 20%`, `Moderate / Gray Zone 20%-35%`, `Elevated >= 35%`) backed by the frozen Random Forest probability estimator (`clinical_diagnosis: false`).

## Project layout

```text
requirements.txt              # single dependency file for local setup and Docker
data/
├── raw/                      # immutable source dataset
└── processed/                # deterministic 80/20 split + SHA-256 manifest
notebooks/
├── 00_data_preparation.ipynb             # Source checks, leakage exclusions & 80/20 split manifest
├── 01_eda.ipynb                          # Train-only EDA, GLM diagnostics, interactions & export
├── 02_baseline_benchmarking.ipynb        # 8-model CV, Stage K EDA bridge, Stage L/M CV & learning curves
├── 03_model_tuning_and_evaluation.ipynb  # 5x3 nested CV, calibration, threshold & one-time holdout
├── 04_explainability_and_error_analysis.ipynb  # Permutation importance, TreeSHAP & 2-way error audit
└── 05_student_clustering.ipynb           # Unsupervised KMeans archetypes (K=3) & post-hoc overlay
src/
└── utils.py                  # leakage-safe pipelines, explainability & clustering helpers
tests/
├── conftest.py               # test path setup
├── test_backend_api.py       # FastAPI contract, aggregate exports & inference gate tests
├── test_frontend_charts.py   # Plotly chart builder tests against real exports
└── test_utils.py             # data contract, feature engineering, CV & clustering tests
app/
├── backend/
│   ├── data/                 # aggregate notebook exports + synthetic fallback fixture
│   ├── data_access.py        # ResearchDataAccess adapter over aggregate JSON exports
│   ├── main.py               # FastAPI endpoints and OpenAPI docs
│   └── schemas.py            # Pydantic response/request contracts
├── frontend/
│   ├── api.py                # HTTPX client; REST only
│   ├── charts.py             # Plotly builders for distributions, heatmaps, SHAP & audits
│   ├── main.py               # NiceGUI multipage application
│   └── theme.py              # Responsive design system and navigation
├── compose.yaml
├── Dockerfile.api
└── Dockerfile.web

.env.example                  # root environment template
```

## Run locally (Windows)

From the repository root, create or activate the Windows virtual environment and install all project dependencies (web app, API, and notebooks):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env  # only if the root .env does not already exist
```

The root `requirements.txt` file is the single dependency source for local development and both Docker images. The frontend loads settings from the repository-root `.env`; exported shell variables take precedence. The example `API_BASE_URL` targets the Docker network, so the local frontend command below overrides it for localhost.

Run the API in one terminal:

```powershell
cd app
..\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --port 8000
```

Run the web app in a second terminal:

```powershell
cd app
$env:WEB_HOST="127.0.0.1"
$env:API_BASE_URL="http://127.0.0.1:8000"
..\.venv\Scripts\python.exe -m frontend.main
```

Open <http://localhost:8080>. FastAPI OpenAPI docs are available at <http://localhost:8000/docs>.

## Run with Docker Compose

```bash
docker compose --env-file .env -f app/compose.yaml up --build
```

The web service is available at <http://localhost:8080>; the API is available at <http://localhost:8000>. Both Compose services load the root `.env`; Compose interpolation also reads it through `--env-file`. The API health check gates frontend startup. Both images install the unified root dependency set.

## Pages

- **The Story** — editorial project introduction, key takeaways, and current research state.
- **Explore** — interactive Plotly distributions (with 95% Wilson CIs), two-way interaction heatmaps (`Gender × Relationship_status`, `CGPA × friend_circle`, etc.), and `K=3` unsupervised student context clusters.
- **Between the Lines** — key research insights, multivariate GLM adjusted odds ratios, Holm-corrected interaction LRTs, and dataset caveats.
- **ML Lab** — interactive 10-feature form + fictional presets returning continuous RF risk probabilities mapped to 3 zones (`Lower`, `Moderate / Gray Zone`, `Elevated`) with subgroup reliability caveats.
- **Observatory** — nested CV model comparisons, one-time holdout evaluation (`ROC-AUC 0.7346`, `PR-AUC 0.4795`), TreeSHAP & permutation importance, and 1-way / 2-way subgroup sensitivity audits.
- **Under the Hood** — service architecture, endpoint list, and live API status.

## REST API

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Service health and research status |
| `GET` | `/api/analytics/status` | Research and aggregate-export connection state |
| `GET` | `/api/analytics/overview` | Aggregate EDA distributions, CIs, and 2-way interactions |
| `GET` | `/api/analytics/findings` | Key findings, GLM odds ratios, interaction LRTs, and clusters |
| `GET` | `/api/demo/profiles` | Fictional interaction profiles |
| `POST` | `/api/demo/inference` | Computes continuous 3-zone probabilistic risk estimate (`Lower` / `Gray Zone` / `Elevated`) with non-clinical caveats |
| `GET` | `/api/models/metadata` | Holdout evaluation metrics, 3-zone risk bands & screening governance metadata |
| `GET` | `/api/models/experiments` | Nested/repeated CV comparisons, TreeSHAP, subgroup audits & clusters |

The frontend makes server-side HTTPX requests to FastAPI. It does not load data files or call model code. `backend.data_access.ResearchDataAccess` serves reviewed exports from `app/backend/data/*.json` and the frozen training pipeline for probabilistic triage (falling back to `DemoDataAccess` if artifacts are absent).

## Data & governance rules

1. Keep test-set (`n=893`) records out of exploratory views and unsupervised clustering.
2. Do not expose student-level training/test records into frontend bundles or API responses.
3. Never frame probabilistic 3-zone scores (`Lower` / `Gray Zone` / `Elevated`) as clinical diagnoses; always preserve subgroup warnings and gray-zone uncertainty.
4. Re-running `notebooks/00_data_preparation.ipynb` through `notebooks/05_student_clustering.ipynb` regenerates the processed split and aggregate JSON exports in `app/backend/data/`.

## Running tests

Run the automated test suite from the repository root:

```powershell
.venv\Scripts\python.exe -m pytest -v
```
