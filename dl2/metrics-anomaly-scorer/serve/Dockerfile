FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN pip install --no-cache-dir numpy==1.26.4 onnxruntime==1.18.1 fastapi==0.110.3 pydantic==2.7.4 uvicorn==0.29.0
COPY app.py lstm_ae.onnx scaler.json ae_config.json ./
RUN useradd --system --uid 10001 svc && chown -R svc /app
USER svc
EXPOSE 8080
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8080", "--workers", "1"]
