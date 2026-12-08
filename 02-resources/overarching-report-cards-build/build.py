"""Build the item-card page from items.json and template.html.

Usage: build.py items.json template.html output.html
"""

import json
import sys
from collections import Counter
from pathlib import Path

# Mechanism fit, keyed by (index section, item name). "to" is what the item fits
# better as or became. Rows come from the two tables in overarching-report.md and
# from the "Right mechanism" section of the item's own report.
FIT = {
    # Better as another type, still open.
    ("Hooks", "hook-context-size"): ("wrong", "status line script (it is wired as `statusLine`)"),
    # Right type, with one part that belongs elsewhere.
    ("Subagents", "information-architect"): ("part", "content-first rule: script check in `ia-proposal`"),
    ("Skills", "information-architect"): ("part", "content-first rule: script check in `ia-proposal`"),
    ("Skills", "case-study"): ("part", "audit document: script output"),
    # Already moved.
    ("Rules", "rule-omlx"): ("moved", "`omlx` skill plus `permissions.deny` entries"),
    ("Skills", "writing-mechanisms-negative-d05"): ("moved", "the agent's system prompt, built by a script"),
    ("Skills", "writing-mechanisms-negative-d15"): ("moved", "the agent's system prompt, built by a script"),
    ("Skills", "image-review"): ("moved", "the image tool"),
    ("Subagents", "sqlite-fts5"): ("moved", "`sqlite` skill plus a thin agent"),
}


def main() -> None:
    items = json.loads(Path(sys.argv[1]).read_text())
    seen = set()
    for item in items:
        key = (item["section"], item["name"])
        if key in FIT:
            item["fit"], item["to"] = FIT[key]
            seen.add(key)
        else:
            item["fit"] = "right"
            item["to"] = ""
        del item["issue"], item["severity"]
    missing = set(FIT) - seen
    if missing:
        sys.exit(f"no such item: {sorted(missing)}")

    data = json.dumps(items, ensure_ascii=False).replace("</", "<\\/")
    page = Path(sys.argv[2]).read_text().replace("__DATA__", data)
    Path(sys.argv[3]).write_text(page)
    print(len(items), "items;", dict(Counter(i["fit"] for i in items)))


main()
