from resilience import build_resilient_session

def test_resilient_session_retries_idempotent_methods_only():
    retry = build_resilient_session(total=4).get_adapter("http://example.test").max_retries
    assert retry.total == 4 and {429, 503}.issubset(set(retry.status_forcelist))
    assert "GET" in retry.allowed_methods and "POST" not in retry.allowed_methods and retry.respect_retry_after_header is True
