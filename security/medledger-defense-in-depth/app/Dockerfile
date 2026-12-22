FROM python:3.12-slim
RUN useradd -u 10001 --no-create-home --shell /usr/sbin/nologin app
WORKDIR /app
COPY server.py /app/server.py
USER 10001
EXPOSE 8080
HEALTHCHECK --interval=15s --timeout=3s --retries=3 CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health', timeout=2)"
CMD ["python3", "-u", "/app/server.py"]
