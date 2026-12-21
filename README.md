# off the transcript.

> **Exploratory Machine Learning Study of Student Survey Mental Health**

A canonical research observatory built with a decoupled **React 19 + TypeScript + Vite** frontend (`app/web/`) and **FastAPI** aggregate-only REST API (`app/backend/`). It is strictly an educational research presentation of the recorded `Depression=Yes` survey outcome—**never** a clinical diagnostic, personal screening, or administrative decision tool.

> **Research scope & primary evaluation:** Completed analysis in `notebooks/00_data_preparation.ipynb` through `notebooks/05_student_clustering.ipynb` spans `4,464` university student survey records (`3,571` development observations with `961` positive labels; `893` historical holdout records untouched during final model development). Primary **internal 3×5×3 repeated nested CV** complete-procedure metrics: **Average Precision `0.503`**, **ROC-AUC `0.744`**, **Brier score `0.1679`**, **Brier skill score `0.146`**, **Log loss `0.5012`**. No independent external evaluation has been performed on the final sigmoid-calibrated Random Forest artifact (`models/research_pipeline.joblib`).

## Live Deployment

- **Frontend (Cloudflare Pages):** https://off-the-transcript.pages.dev
- **Backend API (Render):** https://off-the-transcript-api.onrender.com ([Health](https://off-the-transcript-api.onrender.com/api/health) · [OpenAPI Docs](https://off-the-transcript-api.onrender.com/docs))

## Interface Preview

| Research Overview (Dark Theme) | Research Observatory (Light Theme) |
| --- | --- |
| ![Research Overview](assets/screenshots/overview-dark.png) | ![Research Observatory](assets/screenshots/observatory-light.png) |

| Data & Context Segmentation | Model Behavior Explorer |
| --- | --- |
| ![Data and Context Segmentation](assets/screenshots/data-atlas.png) | ![Model Behavior Explorer](assets/screenshots/screening-lab.png) |

## Canonical Project Layout

```text
requirements.txt                    # Development dependencies (research, notebooks, API, tests)
requirements-api.txt                # Minimal FastAPI runtime dependencies for aggregate-only API
configs/
└── history/                        # Frozen historical phase configs & v1 baseline reference
data/
├── raw/
│   └── Student_Depression_Dataset.csv
├── processed/
│   ├── student_depression_train.csv
│   ├── student_depression_test.csv
│   └── student_depression_split_manifest.json
└── research/
    ├── observatory.json            # Single canonical aggregate-only research export
    └── manifest.json               # Integrity & provenance manifest for observatory & model
models/
└── research_pipeline.joblib        # Canonical final sigmoid-calibrated Random Forest artifact
notebooks/
├── 00_data_preparation.ipynb                 # Data audit, leakage exclusions & deterministic split
├── 01_eda.ipynb                              # Statistical EDA, Wilson CIs & Holm LRTs
├── 02_baseline_benchmarking.ipynb            # 5x3 nested CV model-family comparison
├── 03_model_tuning_and_evaluation.ipynb      # Feature-group ablation & representation tests
├── 04_explainability_and_error_analysis.ipynb # 3x5x3 CV, calibration, permutation & subgroup audit
└── 05_student_clustering.ipynb               # Historical v1 contextual clustering synthesis
src/
└── research/                       # Consolidated functional modules (calibration, export, explainability, etc.)
tests/
├── conftest.py
├── test_backend_api.py             # Canonical API contracts, provenance checks & safety gates
├── test_calibration.py
├── test_candidates.py
├── test_export_and_notebooks.py
├── test_features.py
├── test_framework.py
└── test_utils.py
app/
├── backend/
│   ├── data_access.py              # Validated aggregate-only ResearchDataAccess
│   ├── main.py                     # FastAPI service & OpenAPI docs
│   └── schemas.py                  # Pydantic v2 response models
├── web/
│   ├── src/components/             # Layout shell & Recharts research visualizations
│   ├── src/lib/                    # Typed canonical observatory loader & API client
│   ├── src/pages/                  # Overview (/), Observatory (/observatory), Data & Context (/explorer), Behavior Examples (/lab)
│   └── package.json                # React 19, Vite 6, Tailwind CSS v4 & Recharts
├── compose.yaml
└── Dockerfile.api
```

## Website Narrative & Routes

| Route | Narrative Sections | Purpose |
| --- | --- | --- |
| `/` | **1. Research Overview**, **2. Data & Statistical Evidence** | Study objective, `n=3,571` development scope, primary 3×5×3 nested CV metrics, prominent `In a Relationship` (`0/134` at `0.50`) limitation, and statistical EDA associations. |
| `/observatory` | **3. Modeling & Experiments**, **4. Evaluation & Calibration**, **5. Explainability & Failures**, **7. Limitations & Methodology** | 6-family nested CV comparison, feature-group ablation, learning curves, calibration reliability curves, descriptive probability bands (`<0.20`, `0.20–0.35`, `>=0.35`), held-out permutation importance, and external-validation limitations. |
| `/explorer` | **6. Student Context Segmentation** | Historical v1 `k=3` contextual clustering diagnostics and aggregate subgroup performance table (`n >= 100`). |
| `/lab` | **Synthetic Model Behavior Explorer** | Predefined synthetic example profiles only (arbitrary personal feature inference and clinical screening are disabled). |

## REST API

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Service health and canonical artifact verification status |
| `GET` | `/api/research/status` | Provenance and validation state of `data/research/observatory.json` |
| `GET` | `/api/research/observatory` | Full validated aggregate-only research export with manifest provenance |
| `GET` | `/api/models/metadata` | Complete-procedure CV metrics, candidate RF metrics, historical v1 reference, and final artifact metadata |
| `GET` | `/api/demo/profiles` | Four predefined synthetic example profiles |
| `POST` | `/api/demo/behavior` | Precomputed model behavior for a predefined `profile_id` (arbitrary `features` return `403`) |

## Run Locally (Windows PowerShell)

### 1. Python environment & tests

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest tests -q
```

### 2. FastAPI backend & React frontend

```powershell
uvicorn --app-dir app backend.main:app --host 127.0.0.1 --port 8000
```

```powershell
cd app/web
npm install
npm run dev
```

### 3. Separate Deployment (Cloudflare Pages + Render)

- **Frontend (Cloudflare Pages):**
  - Root directory: `app/web`
  - Build command: `npm run build`
  - Build output directory: `dist` (`app/web/public/_redirects` handles SPA routing)
  - Environment variable: `VITE_API_BASE_URL=https://<your-render-service>.onrender.com`
- **Backend (Render Docker Web Service):**
  - Dockerfile path: `app/Dockerfile.api` (context: repo root)
  - Health check path: `/api/health`
  - Environment variables: `CORS_ALLOW_ORIGINS=https://<your-pages-domain>.pages.dev`
- **Local Docker container:**

```powershell
docker compose -f app/compose.yaml up --build
```

## Evaluation Scope & Limitations

- **Internal development evaluation (`n=3,571`, `961` positive)**: Primary metrics (`AP 0.503`, `ROC-AUC 0.744`, `Brier 0.1679`, `BSS 0.146`, `Log loss 0.5012`) come from internal 3×5×3 repeated nested CV of the complete selection procedure.
- **Historical holdout data (`n=893`)**: Reserved during the initial baseline (`AP 0.4795`, `ROC-AUC 0.7346` on a different uncalibrated RF artifact) and **untouched** during final model development (`evaluated_on_historical_holdout: false`).
- **Independent external validation**: **Not performed.** No clinical, diagnostic, or transportability claims are made.
- **Principal subgroup limitation**: Among `134` positive survey observations in the `In a Relationship` subgroup (`n=1,173`), Random Forest identified `0/134` at the fixed `0.50` threshold across all 3 repeats.
