FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.lock .
RUN python -m pip install --no-cache-dir --require-hashes -r requirements.lock && useradd --create-home --uid 10001 megatron
COPY backend ./backend
COPY frontend ./frontend
COPY target_schema.json .
USER megatron
EXPOSE 8000
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-proxy-headers"]
