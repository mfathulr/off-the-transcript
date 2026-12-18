FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    MPLCONFIGDIR=/tmp/matplotlib \
    WEB_HOST=0.0.0.0 \
    WEB_PORT=7860 \
    API_BASE_URL=http://127.0.0.1:8000 \
    API_TIMEOUT_SECONDS=20

WORKDIR /srv/app

COPY requirements-app.txt /srv/requirements-app.txt
RUN pip install --no-cache-dir -r /srv/requirements-app.txt

COPY app/backend ./backend
COPY app/frontend ./frontend
COPY app/start_hf.py ./start_hf.py
COPY models/frozen_rf_pipeline.joblib /srv/models/frozen_rf_pipeline.joblib

RUN useradd --create-home --uid 10001 appuser && chown -R appuser:appuser /srv/app /srv/models && chmod -R a+rX /srv/app /srv/models
USER appuser

EXPOSE 7860
CMD ["python", "/srv/app/start_hf.py"]
