FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app \
    RIPPLE_HOST=0.0.0.0 \
    RIPPLE_PORT=8765

WORKDIR /app

RUN useradd --create-home --uid 10001 appuser

COPY ripple/requirements.txt ./ripple/requirements.txt
RUN pip install --upgrade pip && pip install -r ripple/requirements.txt

COPY ripple ./ripple

USER appuser

EXPOSE 8765

HEALTHCHECK --interval=10s --timeout=5s --start-period=20s --retries=5 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8765/')"

CMD ["uvicorn", "ripple.server:app", "--host", "0.0.0.0", "--port", "8765"]
