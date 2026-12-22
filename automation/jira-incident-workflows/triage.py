#!/usr/bin/env python3
import os
from jira import JIRA, JIRAError

jira = JIRA(server=os.environ["JIRA_URL"], basic_auth=(os.environ["JIRA_USER"], os.environ["JIRA_TOKEN"]))
info = jira.server_info()
print(f"Connected to {info['serverTitle']} {info['version']} ({info['deploymentType']})")
issue = jira.create_issue(fields={
    "project": {"key": "OPS"}, "issuetype": {"name": "Incident"},
    "summary": "API 5xx rate above 5% on checkout", "description": "Error rate breached threshold at 14:02 UTC.",
    "priority": {"name": "Highest"}, "labels": ["service-checkout", "sev1"],
})
jira.add_comment(issue.key, "Paged on-call engineer.")
jira.transition_issue(issue.key, "Start Progress")
jira.transition_issue(issue.key, "Resolve", comment="Rolled back release 2024.05.3; error rate normal.")
issue = jira.issue(issue.key)
print("Final status:", issue.fields.status.name, "| resolution:", issue.fields.resolution.name)
issue.update(fields={"labels": issue.fields.labels + ["postmortem-required"]})
try:
    jira.transition_issue(issue.key, "Start Progress")
except JIRAError as exc:
    print("Expected failure:", exc.text)
