"""Parse report-index.md and each linked report.md into items.json."""
import json, re, sys
from pathlib import Path

root = Path(sys.argv[1])
out = Path(sys.argv[2])
items = []
section = None
for line in (root / "report-index.md").read_text().splitlines():
    if line.startswith("## "):
        section = line[3:].strip()
        continue
    m = re.match(r"\| \[([^\]]+)\]\(([^)]+)\) \| ([^|]*) \| ([^|]*) \| ([^|]*) \| ([^|]*) \| ([^|]*) \| ?(.*?) ?\|$", line)
    if not m or section is None:
        continue
    name, path, verdict, status, sessions, severity, quotes, issue = [s.strip() for s in m.groups()]
    text = (root / path).read_text()
    fields = dict(re.findall(r"^\| ([A-Z][\w ]*?) \| (.*?) \|$", text, re.M))
    secs = {h: b.strip() for h, b in re.findall(r"^## (.+?)\n(.*?)(?=^## |\Z)", text, re.M | re.S)}
    items.append(dict(name=name, path=path, section=section, verdict=verdict, status=status,
                      sessions=int(sessions or 0), severity=severity, issue=issue,
                      type=fields.get("Type", ""), scope=fields.get("Scope", ""),
                      summary=secs.get("Summary", ""), worked=secs.get("What worked", ""),
                      failed=secs.get("What failed", ""), mechanism=secs.get("Right mechanism", "")))
out.write_text(json.dumps(items, indent=1))
print(len(items))
