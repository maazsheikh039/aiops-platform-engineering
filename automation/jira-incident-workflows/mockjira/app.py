"""Minimal Jira-compatible REST API (subset of Jira Server /rest/api/2) for lab use."""
import base64
import datetime as dt
import re
from typing import Any, Optional
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response

USERS = {"aiops-bot": "s3cr3t-token"}
PROJECTS = {"OPS": {"id": "10000", "key": "OPS", "name": "Operations"}}
ISSUE_TYPES = {"Incident": "10002", "Task": "10003"}
PRIORITIES = {"Highest": "1", "High": "2", "Medium": "3", "Low": "4", "Lowest": "5"}
STATUSES = {"Open": "1", "In Progress": "3", "Resolved": "5", "Closed": "6"}
TRANSITIONS = {
    "11": ("Start Progress", "In Progress"),
    "21": ("Stop Progress", "Open"),
    "31": ("Resolve", "Resolved"),
    "41": ("Close", "Closed"),
    "51": ("Reopen", "Open"),
}
WORKFLOW = {
    "Open": ["11", "31"],
    "In Progress": ["21", "31"],
    "Resolved": ["41", "51"],
    "Closed": ["51"],
}
MAX_RESULTS_CAP = 20

app = FastAPI(title="Mock Jira", version="1.0")
STATE: dict[str, Any] = {}

def reset_state() -> None:
    STATE.clear()
    STATE.update({"issues": {}, "next_id": 10001, "next_num": 1, "next_comment": 20001})

reset_state()

def ts(t: Optional[dt.datetime] = None) -> str:
    t = t or dt.datetime.now(dt.timezone.utc)
    return t.strftime("%Y-%m-%dT%H:%M:%S.000+0000")

def err(status: int, messages=None, errors=None) -> JSONResponse:
    return JSONResponse(status_code=status, content={"errorMessages": messages or [], "errors": errors or {}})

def base(request: Request) -> str:
    return str(request.base_url).rstrip("/")

def name_of(value, key="name"):
    return value.get(key) if isinstance(value, dict) else None

@app.middleware("http")
async def basic_auth(request: Request, call_next):
    path = request.url.path
    if path.startswith("/rest/api/2/") and path != "/rest/api/2/serverInfo":
        header = request.headers.get("authorization", "")
        ok = False
        if header.lower().startswith("basic "):
            try:
                user, _, pwd = base64.b64decode(header[6:]).decode().partition(":")
                ok = USERS.get(user) == pwd
            except Exception:
                ok = False
        if not ok:
            return err(401, ["You are not authenticated. Authentication required to perform this operation."])
    return await call_next(request)

def new_issue(summary, description, priority, labels, issuetype="Incident", created=None, status="Open", resolved=None) -> dict:
    iid = str(STATE["next_id"])
    key = f"OPS-{STATE['next_num']}"
    STATE["next_id"] += 1
    STATE["next_num"] += 1
    created_s = ts(created)
    fields = {
        "project": dict(PROJECTS["OPS"]),
        "issuetype": {"id": ISSUE_TYPES[issuetype], "name": issuetype},
        "summary": summary,
        "description": description,
        "priority": {"id": PRIORITIES[priority], "name": priority},
        "labels": list(labels),
        "status": {"id": STATUSES[status], "name": status},
        "resolution": {"name": "Done"} if resolved else None,
        "resolutiondate": ts(resolved) if resolved else None,
        "created": created_s,
        "updated": ts(resolved) if resolved else created_s,
        "reporter": {"name": "aiops-bot", "displayName": "AIOps Bot"},
    }
    issue = {"id": iid, "key": key, "fields": fields, "comments": []}
    STATE["issues"][key] = issue
    return issue

def find_issue(key_or_id: str) -> Optional[dict]:
    if key_or_id in STATE["issues"]:
        return STATE["issues"][key_or_id]
    for issue in STATE["issues"].values():
        if issue["id"] == key_or_id:
            return issue
    return None

def add_comment_internal(issue: dict, body: str) -> dict:
    comment = {"id": str(STATE["next_comment"]), "body": body, "author": {"name": "aiops-bot", "displayName": "AIOps Bot"}, "created": ts(), "updated": ts()}
    STATE["next_comment"] += 1
    issue["comments"].append(comment)
    issue["fields"]["updated"] = ts()
    return comment

def render_comment(issue: dict, c: dict, b: str) -> dict:
    return dict(c, self=f"{b}/rest/api/2/issue/{issue['id']}/comment/{c['id']}")

def render(issue: dict, request: Request) -> dict:
    b = base(request)
    fields = dict(issue["fields"])
    comments = [render_comment(issue, c, b) for c in issue["comments"]]
    fields["comment"] = {"comments": comments, "maxResults": len(comments), "total": len(comments), "startAt": 0}
    return {"id": issue["id"], "key": issue["key"], "self": f"{b}/rest/api/2/issue/{issue['id']}", "fields": fields}

def set_status(issue: dict, to: str) -> None:
    f = issue["fields"]
    f["status"] = {"id": STATUSES[to], "name": to}
    if to == "Resolved":
        f["resolution"] = {"name": "Done"}
        f["resolutiondate"] = ts()
    elif to == "Open":
        f["resolution"] = None
        f["resolutiondate"] = None
    elif to == "Closed" and not f.get("resolutiondate"):
        f["resolution"] = {"name": "Done"}
        f["resolutiondate"] = ts()
    f["updated"] = ts()

class JQLError(ValueError):
    pass

FIELD_GETTERS = {
    "project": lambda i: [i["fields"]["project"]["key"]],
    "key": lambda i: [i["key"]],
    "status": lambda i: [i["fields"]["status"]["name"]],
    "priority": lambda i: [i["fields"]["priority"]["name"]],
    "issuetype": lambda i: [i["fields"]["issuetype"]["name"]],
    "labels": lambda i: i["fields"]["labels"],
}
SORT_KEYS = {
    "created": lambda i: i["fields"]["created"],
    "updated": lambda i: i["fields"]["updated"],
    "key": lambda i: int(i["key"].split("-")[1]),
    "priority": lambda i: int(i["fields"]["priority"]["id"]),
}
ORDER_RE = re.compile(r"\s+ORDER\s+BY\s+(\w+)(?:\s+(ASC|DESC))?\s*$", re.I)
CLAUSE_RE = re.compile(r"^(\w+)\s*(?:(!=|=)|\s+(not\s+in|in)\s+)\s*(.+)$", re.I)

def _values(raw: str) -> list:
    raw = raw.strip()
    parts = raw[1:-1].split(",") if (raw.startswith("(") and raw.endswith(")")) else [raw]
    return [p.strip().strip('"').strip("'").lower() for p in parts if p.strip()]

def run_jql(jql: str) -> list:
    jql = (jql or "").strip()
    order_field, order_dir = "created", "ASC"
    m = ORDER_RE.search(jql)
    if m:
        order_field, order_dir = m.group(1).lower(), (m.group(2) or "ASC").upper()
        jql = jql[:m.start()].strip()
    preds = []
    if jql:
        for clause in re.split(r"\s+AND\s+", jql, flags=re.I):
            cm = CLAUSE_RE.match(clause.strip())
            if not cm:
                raise JQLError(f"Error in the JQL Query: unable to parse '{clause.strip()}'.")
            field = cm.group(1).lower()
            if field not in FIELD_GETTERS:
                raise JQLError(f"Field '{cm.group(1)}' does not exist or you do not have permission to view it.")
            op = re.sub(r"\s+", " ", (cm.group(2) or cm.group(3)).lower())
            preds.append((field, op, _values(cm.group(4))))
    if order_field not in SORT_KEYS:
        raise JQLError(f"Not able to sort using field '{order_field}'.")
    def match(issue) -> bool:
        for field, op, vals in preds:
            have = [str(v).lower() for v in FIELD_GETTERS[field](issue)]
            hit = any(h in vals for h in have)
            if op in ("=", "in") and not hit:
                return False
            if op in ("!=", "not in") and hit:
                return False
        return True
    result = [i for i in STATE["issues"].values() if match(i)]
    result.sort(key=SORT_KEYS[order_field], reverse=(order_dir == "DESC"))
    return result

@app.get("/rest/api/2/serverInfo")
async def server_info(request: Request):
    return {"baseUrl": base(request), "version": "9.12.0", "versionNumbers": [9, 12, 0], "deploymentType": "Server", "buildNumber": 9120000, "serverTitle": "Mock Jira (AIOps Lab)"}

@app.get("/rest/api/2/myself")
async def myself():
    return {"name": "aiops-bot", "displayName": "AIOps Bot", "active": True}

@app.post("/rest/api/2/issue")
async def create_issue(request: Request):
    try:
        body = await request.json()
    except Exception:
        return err(400, ["Invalid JSON body."])
    f = body.get("fields") if isinstance(body, dict) else None
    if not isinstance(f, dict):
        return err(400, ["Request body must contain a 'fields' object."])
    errors = {}
    if name_of(f.get("project"), "key") not in PROJECTS:
        errors["project"] = "valid project is required"
    if not str(f.get("summary") or "").strip():
        errors["summary"] = "You must specify a summary of the issue."
    itype = name_of(f.get("issuetype"))
    if itype not in ISSUE_TYPES:
        errors["issuetype"] = "valid issue type is required"
    prio = name_of(f.get("priority")) or "Medium"
    if prio not in PRIORITIES:
        errors["priority"] = f"Priority name '{prio}' is not valid"
    labels = f.get("labels", [])
    if not isinstance(labels, list) or any(" " in str(x) for x in labels):
        errors["labels"] = "Labels must be a list of strings without spaces."
    if errors:
        return err(400, [], errors)
    issue = new_issue(f["summary"], f.get("description"), prio, labels, issuetype=itype)
    return JSONResponse(status_code=201, content={"id": issue["id"], "key": issue["key"], "self": f"{base(request)}/rest/api/2/issue/{issue['id']}"})

@app.get("/rest/api/2/issue/{key}")
async def get_issue(key: str, request: Request):
    issue = find_issue(key)
    if issue is None:
        return err(404, ["Issue Does Not Exist"])
    return render(issue, request)

@app.put("/rest/api/2/issue/{key}")
async def update_issue(key: str, request: Request):
    issue = find_issue(key)
    if issue is None:
        return err(404, ["Issue Does Not Exist"])
    body = await request.json()
    f = body.get("fields") or {}
    upd = body.get("update") or {}
    fields = issue["fields"]
    for simple in ("summary", "description"):
        if simple in f:
            fields[simple] = f[simple]
    if "labels" in f:
        fields["labels"] = list(f["labels"])
    if "priority" in f:
        prio = name_of(f["priority"])
        fields["priority"] = {"id": PRIORITIES[prio], "name": prio}
    for op in upd.get("labels", []):
        if "add" in op and op["add"] not in fields["labels"]:
            fields["labels"].append(op["add"])
        if "remove" in op and op["remove"] in fields["labels"]:
            fields["labels"].remove(op["remove"])
    for op in upd.get("comment", []):
        if "add" in op:
            add_comment_internal(issue, op["add"].get("body", ""))
    fields["updated"] = ts()
    return Response(status_code=204)

@app.get("/rest/api/2/issue/{key}/transitions")
async def list_transitions(key: str):
    issue = find_issue(key)
    if issue is None:
        return err(404, ["Issue Does Not Exist"])
    current = issue["fields"]["status"]["name"]
    out = [{"id": tid, "name": TRANSITIONS[tid][0], "to": {"id": STATUSES[TRANSITIONS[tid][1]], "name": TRANSITIONS[tid][1]}} for tid in WORKFLOW[current]]
    return {"expand": "transitions", "transitions": out}

@app.post("/rest/api/2/issue/{key}/transitions")
async def do_transition(key: str, request: Request):
    issue = find_issue(key)
    if issue is None:
        return err(404, ["Issue Does Not Exist"])
    body = await request.json()
    tid = str((body.get("transition") or {}).get("id", ""))
    current = issue["fields"]["status"]["name"]
    if tid not in WORKFLOW[current]:
        return err(400, [f"Transition id '{tid}' is not valid for this issue."])
    set_status(issue, TRANSITIONS[tid][1])
    for op in (body.get("update") or {}).get("comment", []):
        if "add" in op:
            add_comment_internal(issue, op["add"].get("body", ""))
    return Response(status_code=204)

@app.post("/rest/api/2/issue/{key}/comment")
async def post_comment(key: str, request: Request):
    issue = find_issue(key)
    if issue is None:
        return err(404, ["Issue Does Not Exist"])
    body = await request.json()
    text = body.get("body") if isinstance(body, dict) else None
    if not text:
        return err(400, [], {"comment": "Comment body can not be empty!"})
    c = add_comment_internal(issue, text)
    return JSONResponse(status_code=201, content=render_comment(issue, c, base(request)))

@app.get("/rest/api/2/issue/{key}/comment")
async def get_comments(key: str, request: Request):
    issue = find_issue(key)
    if issue is None:
        return err(404, ["Issue Does Not Exist"])
    cs = [render_comment(issue, c, base(request)) for c in issue["comments"]]
    return {"startAt": 0, "maxResults": len(cs), "total": len(cs), "comments": cs}

@app.get("/rest/api/2/search")
async def search(request: Request, jql: str = "", startAt: int = 0, maxResults: int = 50):
    try:
        matches = run_jql(jql)
    except JQLError as exc:
        return err(400, [str(exc)])
    page_size = max(0, min(maxResults, MAX_RESULTS_CAP))
    page = matches[startAt:startAt + page_size]
    return {"expand": "schema,names", "startAt": startAt, "maxResults": page_size, "total": len(matches), "isLast": startAt + page_size >= len(matches), "issues": [render(i, request) for i in page]}

@app.post("/_mock/reset")
async def mock_reset():
    reset_state()
    return {"reset": True}

@app.post("/_mock/seed")
async def mock_seed(count: int = 40):
    reset_state()
    start = dt.datetime(2024, 5, 1, tzinfo=dt.timezone.utc)
    prios = ["Highest", "High", "Medium", "Low"]
    base_hours = {"Highest": 2, "High": 5, "Medium": 18, "Low": 60}
    services = ["payments", "checkout", "search", "auth", "catalog"]
    for i in range(count):
        p, svc = prios[i % 4], services[i % 5]
        created = start + dt.timedelta(hours=6 * i)
        if i % 5 == 0:
            status, resolved = ("Open" if i % 10 == 0 else "In Progress"), None
        else:
            status = "Resolved"
            resolved = created + dt.timedelta(hours=base_hours[p] + 3 * (i % 3))
        new_issue(f"[{svc}] synthetic incident {i+1}", "Seeded by the lab", p, [f"service-{svc}", "seeded"], created=created, status=status, resolved=resolved)
    return {"seeded": count}
