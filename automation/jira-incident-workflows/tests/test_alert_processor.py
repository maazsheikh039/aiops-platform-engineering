from alert_processor import process_alert

class FakeIssue:
    def __init__(self, key): self.key = key

class FakeJira:
    def __init__(self, open_tickets=None):
        self.open_tickets = open_tickets or {}
        self.calls = []
    def search_issues(self, jql, maxResults=50, **kwargs):
        self.calls.append(("search", jql))
        return [FakeIssue(k) for lbl, k in self.open_tickets.items() if f'"{lbl}"' in jql]
    def create_issue(self, fields):
        self.calls.append(("create", fields))
        return FakeIssue("OPS-100")
    def add_comment(self, key, body): self.calls.append(("comment", key, body))
    def transition_issue(self, key, transition, comment=None): self.calls.append(("transition", key, transition, comment))

def alert(status="firing", severity="critical", fp="ff00"):
    return {"status": status, "fingerprint": fp, "startsAt": "2024-06-03T08:00:00Z", "endsAt": "2024-06-03T09:00:00Z", "labels": {"alertname": "DiskFull", "severity": severity, "service": "payments"}, "annotations": {"summary": "disk 95%"}}

def test_new_critical_alert_creates_highest_priority_ticket():
    jira = FakeJira()
    assert process_alert(jira, alert()) == ("CREATE", "OPS-100")

def test_refiring_alert_comments_on_existing_ticket():
    jira = FakeJira({"alert-ff00": "OPS-9"})
    assert process_alert(jira, alert()) == ("COMMENT", "OPS-9")

def test_resolved_alert_resolves_existing_ticket():
    jira = FakeJira({"alert-ff00": "OPS-9"})
    assert process_alert(jira, alert(status="resolved")) == ("RESOLVE", "OPS-9")

def test_info_alert_is_skipped_without_any_api_call():
    jira = FakeJira()
    assert process_alert(jira, alert(severity="info")) == ("SKIP", None) and jira.calls == []

def test_resolved_alert_without_ticket_is_skipped():
    jira = FakeJira()
    assert process_alert(jira, alert(status="resolved")) == ("SKIP", None)
