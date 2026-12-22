# AIOps Anomaly Detection & Serving

- Telemetry & log parsing (`gen_data.py`, `parse_logs.py`)
- Windowing & scaling (`common.py`)
- Forecasters (`train_forecast.py`), LSTM Autoencoder (`train_lstm_ae.py`), DeepLog (`deeplog.py`), Transformer (`transformer_cls.py`)
- ONNX export & parity (`export_onnx.py`)
- Containerised FastAPI scorer (`serve/Dockerfile`, `serve/app.py`)
