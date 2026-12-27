import json
from pathlib import Path
from aiops_bot.config import AppConfig
from aiops_bot.webhook import handle_alertmanager_payload

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "alertmanager_firing.json"


def test_webhook_remediates_only_firing_alerts(tmp_path):
    cfg = AppConfig.model_validate({
        "prometheus_url": "http://127.0.0.1:9090",
        "services": [
            {"name": "orders-1", "container": "orders-1", "health_url": "http://127.0.0.1:8001/health"},
            {"name": "orders-2", "container": "orders-2", "health_url": "http://127.0.0.1:8002/health"},
        ],
        "remediation": {
            "dry_run": True,
            "cooldown_seconds": 300,
            "max_restarts_per_hour": 3,
            "state_file": str(tmp_path / "state.json"),
        },
    })
    payload = json.loads(FIXTURE.read_text())
    actions = handle_alertmanager_payload(payload, cfg, execute=False)
    assert len(actions) == 1
    assert actions[0]["container"] == "orders-2"
    assert actions[0]["action"] == "dry-run"
