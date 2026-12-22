import json, pytest, responses
from responses import matchers
from jira_client import JiraAPIError, JiraClient

BASE = "http://jira.test"
API = f"{BASE}/rest/api/2"

@pytest.fixture
def client(): return JiraClient(BASE, "bot", "tok")

@responses.activate
def test_create_issue_sends_expected_payload(client):
    responses.add(responses.POST, f"{API}/issue", status=201, json={"id": "10007", "key": "OPS-7", "self": f"{API}/issue/10007"})
    assert client.create_issue("Disk full", "details", priority="High", labels=["host-db-01"])["key"] == "OPS-7"
    assert responses.calls[0].request.headers["Authorization"].startswith("Basic ")

@responses.activate
def test_field_errors_are_exposed(client):
    responses.add(responses.POST, f"{API}/issue", status=400, json={"errorMessages": [], "errors": {"summary": "You must specify a summary of the issue."}})
    with pytest.raises(JiraAPIError) as exc:
        client.create_issue("", "x")
    assert exc.value.status == 400 and "summary" in exc.value.errors

@responses.activate
def test_401_message_is_readable(client):
    responses.add(responses.GET, f"{API}/issue/OPS-1", status=401, json={"errorMessages": ["You are not authenticated."], "errors": {}})
    with pytest.raises(JiraAPIError, match="HTTP 401: You are not authenticated"):
        client.get_issue("OPS-1")

@responses.activate
def test_search_follows_pagination(client):
    jql = "project = OPS"
    responses.add(responses.GET, f"{API}/search", json={"startAt": 0, "maxResults": 2, "total": 3, "issues": [{"key": "OPS-1"}, {"key": "OPS-2"}]}, match=[matchers.query_param_matcher({"jql": jql, "startAt": "0", "maxResults": "2"})])
    responses.add(responses.GET, f"{API}/search", json={"startAt": 2, "maxResults": 2, "total": 3, "issues": [{"key": "OPS-3"}]}, match=[matchers.query_param_matcher({"jql": jql, "startAt": "2", "maxResults": "2"})])
    assert [i["key"] for i in client.search(jql, page_size=2)] == ["OPS-1", "OPS-2", "OPS-3"]

@responses.activate
def test_transition_by_name_posts_discovered_id(client):
    responses.add(responses.GET, f"{API}/issue/OPS-5/transitions", json={"transitions": [{"id": "11", "name": "Start Progress"}, {"id": "31", "name": "Resolve"}]})
    responses.add(responses.POST, f"{API}/issue/OPS-5/transitions", status=204, match=[matchers.json_params_matcher({"transition": {"id": "31"}})])
    client.transition("OPS-5", "resolve")
    assert responses.calls[1].request.method == "POST"

@responses.activate
def test_unknown_transition_raises_value_error(client):
    responses.add(responses.GET, f"{API}/issue/OPS-5/transitions", json={"transitions": [{"id": "11", "name": "Start Progress"}]})
    with pytest.raises(ValueError, match="not available"):
        client.transition("OPS-5", "Fly to the moon")
