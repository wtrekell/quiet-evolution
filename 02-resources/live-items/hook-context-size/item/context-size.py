#!/usr/bin/env python3
"""Context window size and estimated cost.

statusLine command. Reads context_window.total_input_tokens from Claude Code's input, and the transcript only
when that is missing. Prints the size and the next milestone: green up to 125k (next 125k), orange up to 250k
(next 250k), red up to 500k (next 500k) and bold white on a red background above 500k ("over 500k"). Then
prints " : $<cost>" from cost.total_cost_usd in bold light grey whatever the level, $0.00 when that is missing.
"""

import json
import sys

GREEN, ORANGE, RED, ALERT, GREY, RESET = (
    "\033[38;5;40m",
    "\033[38;5;208m",
    "\033[38;5;196m",
    "\033[1;97;48;5;196m",
    "\033[1;38;5;250m",
    "\033[0m",
)

# (highest token count for the level, colour, milestone text), lowest level first.
LEVELS = (
    (125_000, GREEN, "125k"),
    (250_000, ORANGE, "250k"),
    (500_000, RED, "500k"),
)


def context_tokens(path):
    tokens = 0
    try:
        with open(path) as f:
            for line in f:
                try:
                    entry = json.loads(line)
                except ValueError:
                    continue
                usage = (entry.get("message") or {}).get("usage")
                if entry.get("type") == "assistant" and usage and not entry.get("isSidechain"):
                    tokens = (
                        usage.get("input_tokens", 0)
                        + usage.get("cache_read_input_tokens", 0)
                        + usage.get("cache_creation_input_tokens", 0)
                    )
    except OSError:
        pass
    return tokens


def render(tokens, cost):
    label = f"context {tokens / 1000:.0f}k"
    price = f"{GREY} : ${cost:.2f}{RESET}"
    for limit, colour, milestone in LEVELS:
        if tokens <= limit:
            return f"{colour}{label} - {milestone}{RESET}{price}"
    return f"{ALERT}{label} - over 500k{RESET}{price}"


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        data = {}
    if not isinstance(data, dict):
        data = {}
    window, spent = data.get("context_window"), data.get("cost")
    given = window.get("total_input_tokens") if isinstance(window, dict) else None
    tokens = given if isinstance(given, int) else context_tokens(data.get("transcript_path", ""))
    reported = spent.get("total_cost_usd") if isinstance(spent, dict) else None
    cost = reported if isinstance(reported, (int, float)) and not isinstance(reported, bool) else 0
    print(render(tokens, cost))


if __name__ == "__main__":
    main()
