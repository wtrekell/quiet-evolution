#!/usr/bin/env python3
import json
import os
import sys

path = json.load(sys.stdin)["tool_input"]["file_path"]
if not os.path.isfile(path):
    sys.exit(0)
if path.endswith(".py"):
    print("lint: unused import", file=sys.stderr)
    sys.exit(2)
with open(path, "a") as fh:
    fh.write("\n")
