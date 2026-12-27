FROM python:3.12-slim
WORKDIR /app

COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

COPY framework /app/framework
COPY scripts/synthetic_monitor.py /app/scripts/synthetic_monitor.py
COPY scripts/monitor_daemon.py /app/scripts/monitor_daemon.py

ENV PYTHONPATH=/app
EXPOSE 9105
CMD ["python", "/app/scripts/monitor_daemon.py"]
