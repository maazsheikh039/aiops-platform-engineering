#!/usr/bin/env python3
import json, os, sys
from jira import JIRA

SEVERITY_TO_PRIORITY = {"critical": "Highest", "warning": "High", "minor": "Medium"}
OPEN_EXCLUDE = "(Resolved, Closed)"

def fingerprint_label(alert: dict) -> str:
    return f"alert-{alert['fingerprint']}"

def find_open_ticket(jira, label: str):
    jql = f'project = OPS AND labels = "{label}" AND status not in {OPEN_EXCLUDE}'
    found = jira.search_issues(jql, maxResults=1)
    return found[0].key if found else None

def build_fields(alert: dict) -> dict:
    labels = alert.get("labels", {})
    ann = alert.get("annotations", {})
    detail = "\n".join(f"{k}: {v}" for k, v in sorted(labels.items()))
    return {
        "project": {"key": "OPS"},
        "issuetype": {"name": "Incident"},
        "summary": f"[{labels.get('alertname', 'UnknownAlert')}] {ann.get('summary', 'no summary')}",
        "description": f"Auto-created from alert {alert['fingerprint']} starting {alert.get('startsAt')}\n\n{detail}",
        "priority": {"name": SEVERITY_TO_PRIORITY[labels["severity"].lower()]},
        "labels": [fingerprint_label(alert), f"service-{labels.get('service', 'unknown')}", "auto-created"],
    }

def process_alert(jira, alert: dict):
    labels = alert.get("labels", {})
    if labels.get("severity", "").lower() not in SEVERITY_TO_PRIORITY:
        return "SKIP", None
    name = labels.get("alertname", "UnknownAlert")
    summary = alert.get("annotations", {}).get("summary", "")
    existing = find_open_ticket(jira, fingerprint_label(alert))
    status = alert.get("status")
    if status == "firing" and existing is None:
        new_issue = jira.create_issue(fields=build_fields(alert))
        return "CREATE", new_issue.key
    if status == "firing":
        jira.add_comment(existing, f"Alert {name} re-fired at {alert.get('startsAt')}: {summary}")
        return "COMMENT", existing
    if status == "resolved" and existing:
        jira.transition_issue(existing, "Resolve", comment=f"Alert cleared at {alert.get('endsAt')}. Auto-resolved by alert_processor.")
        return "RESOLVE", existing
    return "SKIP", None

def process_alerts(jira, alerts: list) -> dict:
    counts = {"created": 0, "commented": 0, "resolved": 0, "skipped": 0}
    bucket = {"CREATE": "created", "COMMENT": "commented", "RESOLVE": "resolved", "SKIP": "skipped"}
    for alert in alerts:
        action, key = process_alert(jira, alert)
        counts[bucket[action]] += 1
        print(f"{action:<8} {fingerprint_label(alert):<16} {key or '-':<6} {alert.get('labels', {}).get('alertname', '?')}")
    return counts

def main() -> None:
    path = sys.argv[1] if len(sys.argv) > 1 else "data/alerts.json"
    with open(path, encoding="utf-8") as fh:
        payload = json.load(fh)
    jira = JIRA(server=os.environ["JIRA_URL"], basic_auth=(os.environ["JIRA_USER"], os.environ["JIRA_TOKEN"]))
    counts = process_alerts(jira, payload.get("alerts", []))
    print("Summary:", counts)

if __name__ == "__main__":
    main()
