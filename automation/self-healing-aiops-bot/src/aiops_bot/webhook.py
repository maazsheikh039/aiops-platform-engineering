"""Alertmanager v4 webhook receiver for event-driven remediation."""
import json
import logging
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List
from aiops_bot.config import AppConfig
from aiops_bot.logging_setup import kv
from aiops_bot.prom import instance_to_service
from aiops_bot.remediate import Remediator

log = logging.getLogger("aiops_bot.webhook")


def handle_alertmanager_payload(payload: Dict[str, Any], cfg: AppConfig, execute: bool = False) -> List[Dict[str, Any]]:
    """Parse an Alertmanager v4 payload and remediate firing alerts through guardrails."""
    service_to_container = {s.name: s.container for s in cfg.services}
    remediator = Remediator(cfg.remediation)
    dry_run = False if execute else None
    actions: List[Dict[str, Any]] = []
    seen = set()

    for alert in payload.get("alerts", []):
        if alert.get("status") != "firing":
            continue
        labels = alert.get("labels") or {}
        instance = labels.get("instance", "")
        service_name = instance_to_service(instance) if instance else ""
        container = service_to_container.get(service_name, service_name)
        if not container or container in seen:
            continue
        seen.add(container)
        alert_name = labels.get("alertname", "alert")
        reason = f"alertmanager:{alert_name} ({instance or 'unknown'})"
        actions.append(remediator.remediate(container, reason, dry_run=dry_run))

    return actions


def make_handler(cfg: AppConfig, execute: bool):
    class AlertHandler(BaseHTTPRequestHandler):
        def do_POST(self):
            if self.path != "/alert":
                self.send_response(404)
                self.end_headers()
                return
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length)
            try:
                payload = json.loads(raw.decode("utf-8") or "{}")
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(exc)}).encode("utf-8"))
                return

            actions = handle_alertmanager_payload(payload, cfg, execute=execute)
            body = json.dumps(actions, default=str).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, fmt: str, *args) -> None:
            log.debug("webhook http", extra=kv(detail=fmt % args))

    return AlertHandler


def serve_webhook(cfg: AppConfig, port: int = 9099, execute: bool = False) -> None:
    server = ThreadingHTTPServer(("0.0.0.0", port), make_handler(cfg, execute=execute))
    log.info("webhook server listening", extra=kv(host="0.0.0.0", port=port, execute=execute))
    try:
        server.serve_forever()
    finally:
        server.server_close()
