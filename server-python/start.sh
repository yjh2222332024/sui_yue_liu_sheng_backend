#!/bin/bash
set -e

if [ "$SERVICE_TYPE" = "worker" ]; then
    echo "Starting Celery worker..."
    celery -A app.celery_app worker --loglevel=info
else
    echo "Starting FastAPI server..."
    uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}
fi
