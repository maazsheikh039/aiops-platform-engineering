#!/usr/bin/env python3
import os
from pathlib import Path
import pandas as pd
from jira import JIRA

SLA_HOURS = {"Highest": 4, "High": 8, "Medium": 24, "Low": 72}
PRIORITY_ORDER = ["Highest", "High", "Medium", "Low"]
OPEN_STATUSES = {"Open", "In Progress"}
ESCALATION_LABEL = "sla-breached"
JIRA_TS = "%Y-%m-%dT%H:%M:%S.%f%z"
OUT = Path("reports")

def connect() -> JIRA:
    return JIRA(server=os.environ["JIRA_URL"], basic_auth=(os.environ["JIRA_USER"], os.environ["JIRA_TOKEN"]))

def fetch_incidents(jira: JIRA) -> pd.DataFrame:
    issues = jira.search_issues("project = OPS AND issuetype = Incident ORDER BY created ASC", maxResults=False)
    rows = []
    for i in issues:
        labels = list(i.fields.labels or [])
        service = next((x.split("-", 1)[1] for x in labels if x.startswith("service-")), "unknown")
        rows.append({"key": i.key, "priority": i.fields.priority.name, "status": i.fields.status.name, "service": service, "labels": labels, "created": i.fields.created, "resolved": i.fields.resolutiondate})
    df = pd.DataFrame(rows)
    df["created"] = pd.to_datetime(df["created"], format=JIRA_TS, utc=True)
    df["resolved"] = pd.to_datetime(df["resolved"], format=JIRA_TS, utc=True)
    df["sla_hours"] = df["priority"].map(SLA_HOURS)
    df["resolution_hours"] = (df["resolved"] - df["created"]).dt.total_seconds() / 3600
    df["breached"] = df["resolution_hours"] > df["sla_hours"]
    return df

def mttr_by_priority(df: pd.DataFrame) -> pd.DataFrame:
    resolved = df[df["resolved"].notna()]
    table = (resolved.groupby("priority").agg(resolved=("key", "count"), mttr_hours=("resolution_hours", "mean"), breaches=("breached", "sum")).reindex(PRIORITY_ORDER).reset_index())
    table["mttr_hours"] = table["mttr_hours"].round(2)
    table["breaches"] = table["breaches"].astype(int)
    table.insert(3, "sla_hours", table["priority"].map(SLA_HOURS))
    return table

def open_by_service(df: pd.DataFrame) -> pd.DataFrame:
    open_df = df[df["status"].isin(OPEN_STATUSES)]
    return open_df.groupby("service").agg(open_incidents=("key", "count"), oldest_created=("created", "min")).reset_index().sort_values("open_incidents", ascending=False)

def escalate_stale(jira: JIRA, df: pd.DataFrame, now: pd.Timestamp) -> list:
    open_df = df[df["status"].isin(OPEN_STATUSES)].copy()
    age_hours = (now - open_df["created"]).dt.total_seconds() / 3600
    already = open_df["labels"].apply(lambda labels: ESCALATION_LABEL in labels)
    stale = open_df[(age_hours > open_df["sla_hours"]) & ~already].sort_values("created")
    escalated = []
    for key in stale["key"]:
        issue = jira.issue(key)
        issue.update(fields={"labels": list(issue.fields.labels) + [ESCALATION_LABEL]})
        jira.add_comment(key, f"SLA of {SLA_HOURS[issue.fields.priority.name]}h breached; escalated automatically by report.py.")
        escalated.append(key)
    return escalated

def main() -> None:
    OUT.mkdir(exist_ok=True)
    jira = connect()
    df = fetch_incidents(jira)
    mttr = mttr_by_priority(df)
    obs = open_by_service(df)
    escalated = escalate_stale(jira, df, pd.Timestamp.now(tz="UTC"))
    print(f"Escalated {len(escalated)} stale incident(s): {', '.join(escalated) or ''}")
    df.assign(labels=df["labels"].str.join(";")).to_csv(OUT / "incidents.csv", index=False)
    mttr.to_csv(OUT / "mttr_by_priority.csv", index=False)
    obs.to_csv(OUT / "open_by_service.csv", index=False)

if __name__ == "__main__":
    main()
