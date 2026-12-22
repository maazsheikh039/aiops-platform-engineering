"""Retry/backoff configuration for Jira API sessions."""
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

RETRY_STATUSES = (429, 500, 502, 503, 504)
IDEMPOTENT = ("GET", "HEAD", "PUT", "DELETE", "OPTIONS")

def build_resilient_session(total: int = 4, backoff_factor: float = 0.5, allowed_methods=IDEMPOTENT) -> requests.Session:
    retry = Retry(
        total=total, connect=total, read=total, status=total,
        backoff_factor=backoff_factor, status_forcelist=RETRY_STATUSES,
        allowed_methods=frozenset(allowed_methods), respect_retry_after_header=True, raise_on_status=True,
    )
    session = requests.Session()
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    return session
