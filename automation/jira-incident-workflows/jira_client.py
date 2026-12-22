"""A small, explicit Jira REST API v2 client built directly on requests."""
from __future__ import annotations
import os
from typing import Any, Iterator, Optional
import requests

class JiraAPIError(Exception):
    def __init__(self, status: int, messages: list, errors: Optional[dict] = None):
        self.status = status
        self.messages = list(messages)
        self.errors = errors or {}
        parts = self.messages + [f"{k}: {v}" for k, v in self.errors.items()]
        super().__init__(f"HTTP {status}: {'; '.join(parts) or 'no details'}")

class JiraClient:
    def __init__(self, base_url: str, user: str, token: str, session: Optional[requests.Session] = None, timeout: float = 10.0):
        self.base_url = base_url.rstrip("/")
        self.api = f"{self.base_url}/rest/api/2"
        self.timeout = timeout
        self.session = session or requests.Session()
        self.session.auth = (user, token)
        self.session.headers.update({"Accept": "application/json", "Content-Type": "application/json"})

    @classmethod
    def from_env(cls, **kwargs) -> "JiraClient":
        return cls(os.environ["JIRA_URL"], os.environ["JIRA_USER"], os.environ["JIRA_TOKEN"], **kwargs)

    def _request(self, method: str, path: str, **kwargs) -> Any:
        kwargs.setdefault("timeout", self.timeout)
        resp = self.session.request(method, self.api + path, **kwargs)
        if resp.status_code >= 400:
            try:
                body = resp.json()
            except ValueError:
                body = {}
            messages = body.get("errorMessages") or [] if isinstance(body, dict) else []
            errors = body.get("errors") or {} if isinstance(body, dict) else {}
            if not messages and not errors:
                messages = [resp.reason or "Unknown error"]
            raise JiraAPIError(resp.status_code, messages, errors)
        if resp.status_code == 204 or not resp.content:
            return None
        return resp.json()

    def server_info(self) -> dict: return self._request("GET", "/serverInfo")
    def get_issue(self, key: str) -> dict: return self._request("GET", f"/issue/{key}")
    def create_issue(self, summary: str, description: str, priority: str = "Medium", labels: Optional[list] = None, issuetype: str = "Incident", project: str = "OPS") -> dict:
        payload = {"fields": {"project": {"key": project}, "issuetype": {"name": issuetype}, "summary": summary, "description": description, "priority": {"name": priority}, "labels": labels or []}}
        return self._request("POST", "/issue", json=payload)
    def add_comment(self, key: str, body: str) -> dict:
        return self._request("POST", f"/issue/{key}/comment", json={"body": body})
    def transitions(self, key: str) -> list:
        return self._request("GET", f"/issue/{key}/transitions")["transitions"]
    def transition(self, key: str, name: str, comment: Optional[str] = None) -> None:
        available = {t["name"].lower(): t["id"] for t in self.transitions(key)}
        tid = available.get(name.lower())
        if tid is None:
            raise ValueError(f"Transition '{name}' not available for {key}; choose from {sorted(available)}")
        payload: dict = {"transition": {"id": tid}}
        if comment:
            payload["update"] = {"comment": [{"add": {"body": comment}}]}
        self._request("POST", f"/issue/{key}/transitions", json=payload)
    def search(self, jql: str, page_size: int = 50) -> Iterator[dict]:
        start = 0
        while True:
            page = self._request("GET", "/search", params={"jql": jql, "startAt": start, "maxResults": page_size})
            issues = page.get("issues", [])
            yield from issues
            start += len(issues)
            if not issues or start >= page.get("total", 0):
                break
