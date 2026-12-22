#!/usr/bin/env python3
import csv
from collections import Counter
import tm_medledger as m

m.tm.check()
m.tm.resolve()
findings = m.tm.findings
print(f'Total findings: {len(findings)}')
for sev, n in Counter(getattr(f, 'severity', 'n/a') for f in findings).most_common():
    print(f'  {sev:<10} {n}')
with open('../reports/threats.csv', 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['threat_id', 'severity', 'target', 'description'])
    for f in findings:
        target = getattr(f, 'target', None) or getattr(getattr(f, 'element', None), 'name', '?')
        w.writerow([f.threat_id, getattr(f, 'severity', ''), str(target), f.description])
