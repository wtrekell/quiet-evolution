#!/usr/bin/env python3
"""Refresh prices.json, the token prices transcript_cost.py uses, from the provider's pricing page.

Usage:
    update_prices.py [--check] [--prices FILE] [--page FILE]

Fetches SOURCE (the page as markdown), reads the model table under "## Model pricing"
(base input, 5m cache writes, 1h cache writes, cache hits, output, in USD per million
tokens), the prompt-length tiers some models have ("(for prompts over 100,000 tokens)"),
and the fast mode and US-only inference multipliers where the page states them; a
multiplier the page doesn't state keeps its old value. Then it writes prices.json with
today's date as "checked" and prints the models added, removed and changed.

  --check   print the differences without writing; exit 1 if there are any
  --page    read the page from a file instead of fetching it

Exit codes: 0 written (or, with --check, nothing differs), 1 --check found differences,
2 the page could not be fetched or parsed. On 2 prices.json is left as it was. A table
with fewer than MIN_MODELS models counts as a parse failure, not an update.
"""

import argparse
import json
import os
import re
import sys
import tempfile
import urllib.request
from datetime import date

PRICES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "prices.json")
SOURCE = "https://platform.claude.com/docs/en/about-claude/pricing.md"
FETCH_TIMEOUT_S = 20
MIN_MODELS = (
    5  # fewer models than this means the page changed shape, not that models were withdrawn
)
# The model table's columns, in the order prices.json stores them; matched by how the header starts.
COLUMNS = ("base input", "5m cache write", "1h cache write", "cache hit", "output")


class PriceError(Exception):
    """The page could not be fetched or read. The message is one line, fit for the report."""


def fetch(url=SOURCE, timeout=FETCH_TIMEOUT_S):
    try:
        req = urllib.request.Request(  # noqa: S310 deliberate fetch of the pricing page
            url, headers={"User-Agent": "wt-session-review/update_prices"}
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 same deliberate fetch
            return resp.read().decode("utf-8", errors="replace")
    except (OSError, ValueError) as e:  # URLError, HTTPError and timeouts are all OSError
        raise PriceError(f"could not fetch {url}: {e}") from None


# ---------- parsing ----------


def section(text, heading):
    """The text under a markdown heading, up to the next heading of the same or a higher level."""
    m = re.search(rf"^(#+) {re.escape(heading)}\s*$", text, re.M)
    if not m:
        return ""
    rest = text[m.end() :]
    end = re.search(rf"^#{{1,{len(m.group(1))}}} ", rest, re.M)
    return rest[: end.start()] if end else rest


def table_rows(text):
    """The first markdown table in text, as lists of cells, header first, separator left out."""
    rows = []
    for line in text.splitlines():
        if line.lstrip().startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                rows.append(cells)
        elif rows:
            break
    return rows


def plain(cell):
    """A cell without footnote markers and without its parentheticals ("(limited availability)")."""
    cell = re.sub(r"<sup>.*?</sup>", "", cell)
    while True:
        stripped = re.sub(r"\s*\((?:[^()]|\([^()]*\))*\)", "", cell)
        if stripped == cell:
            return cell.strip()
        cell = stripped


def model_id(name):
    """'Claude Opus 5.5' -> 'claude-opus-5-5'."""
    mid = re.sub(r"[\s.]+", "-", plain(name).lower()).strip("-")
    if not re.fullmatch(r"claude(-[a-z0-9]+)+", mid):
        raise PriceError(f"unexpected model name in the pricing table: {plain(name)!r}")
    return mid


def dollars(cell, name):
    m = re.search(r"\$\s*([\d,]*\.?\d+)\s*(?:USD\s*)?/\s*MTok", re.sub(r"<sup>.*?</sup>", "", cell))
    if not m:
        raise PriceError(f"unreadable price {cell!r} for {name}")
    return float(m.group(1).replace(",", ""))


def parse(text):
    """The prices on the page.

    {"models": {id: [5 rates]}, "long_prompt": {id: {"threshold", "rates"}},
    "fast_multiplier": x or None, "geo_multiplier": x or None}. Raises PriceError.
    """
    rows = table_rows(section(text, "Model pricing"))
    if not rows:
        raise PriceError("no model table under '## Model pricing'")
    header = [h.lower() for h in rows[0]]
    cols = []
    for want in COLUMNS:
        hit = [i for i, h in enumerate(header) if h.startswith(want)]
        if not hit:
            raise PriceError(
                f"the model table has no '{want}' column (columns: {', '.join(rows[0])})"
            )
        cols.append(hit[0])
    models, long_prompt = {}, {}
    for row in rows[1:]:
        if len(row) < len(header):
            raise PriceError(f"short row in the model table: {row[0]!r}")
        mid = model_id(row[0])
        rates = [dollars(row[i], mid) for i in cols]
        tier = re.search(r"\(for prompts (up to|over) ([\d,]+) tokens\)", row[0])
        if tier and tier.group(1) == "over":
            long_prompt[mid] = {"threshold": int(tier.group(2).replace(",", "")), "rates": rates}
        else:
            models[mid] = rates
    if len(models) < MIN_MODELS:
        raise PriceError(
            f"the model table gave only {len(models)} models (at least {MIN_MODELS} expected)"
        )
    missing = sorted(set(long_prompt) - set(models))
    if missing:
        raise PriceError(f"a long-prompt tier without its base row: {', '.join(missing)}")
    return {
        "models": models,
        "long_prompt": long_prompt,
        "fast_multiplier": fast_multiplier(text, models),
        "geo_multiplier": geo_multiplier(text),
    }


def fast_multiplier(text, models):
    """The fast mode multiplier: the page lists fast input and output prices per model; when every
    one is the same multiple of that model's standard price, that multiple. Else None."""
    ratios = set()
    for row in table_rows(section(text, "Fast mode pricing"))[1:]:
        if len(row) < 3:
            continue
        for name in plain(row[0]).split("/"):
            base = models.get(model_id(name))
            if not base:
                return None
            ratios.add(round(dollars(row[1], name) / base[0], 4))
            ratios.add(round(dollars(row[2], name) / base[4], 4))
    return ratios.pop() if len(ratios) == 1 else None


def geo_multiplier(text):
    """The US-only inference (inference_geo "us") multiplier the page states, or None."""
    m = re.search(r"(\d+(?:\.\d+)?)x multiplier", section(text, "Data residency pricing"))
    return float(m.group(1)) if m else None


# ---------- prices.json ----------


def load(path):
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError) as e:
        raise PriceError(f"could not read {path}: {e}") from None


def build(old, parsed, today):
    """The new prices.json.

    The page's prices, and each multiplier the page states (else the old one).
    """

    def keep(key, default):
        return parsed[key] if parsed.get(key) is not None else old.get(key, default)

    return {
        "checked": today,
        "source": SOURCE,
        "units": (
            "USD per million tokens: input, 5m cache write, 1h cache write, cache read, output"
        ),
        "models": parsed["models"],
        "long_prompt": parsed["long_prompt"],
        "fast_multiplier": keep("fast_multiplier", 1.0),
        "geo_multiplier": keep("geo_multiplier", 1.0),
    }


def diff(old, new):
    """Lines naming each model added, removed or repriced, and each changed tier or multiplier."""
    out = []
    for table, label in (("models", ""), ("long_prompt", " (long-prompt tier)")):
        a, b = old.get(table) or {}, new.get(table) or {}
        out += [f"added {m}{label}: {b[m]}" for m in sorted(set(b) - set(a))]
        out += [f"removed {m}{label}: {a[m]}" for m in sorted(set(a) - set(b))]
        out += [
            f"changed {m}{label}: {a[m]} -> {b[m]}" for m in sorted(set(a) & set(b)) if a[m] != b[m]
        ]
    for key in ("fast_multiplier", "geo_multiplier"):
        if old.get(key) != new.get(key):
            out.append(f"changed {key}: {old.get(key)} -> {new.get(key)}")
    return out


def dumps(data):
    """prices.json text with each model's rates on one line, so a diff shows which model changed."""
    text = json.dumps(data, indent=2)
    return (
        re.sub(
            r"\[\s+([^\[\]]*?)\s+\]", lambda m: "[" + re.sub(r",\s+", ", ", m.group(1)) + "]", text
        )
        + "\n"
    )


def save(path, data):
    """Write atomically, so a parallel reader sees the old file or the new one, never half.

    A linked path is written at its target, so the replace keeps the link and the one copy it
    points to.
    """
    path = os.path.realpath(path)
    mode = os.stat(path).st_mode & 0o777 if os.path.exists(path) else 0o644
    fd, tmp = tempfile.mkstemp(
        dir=os.path.dirname(os.path.abspath(path)), prefix=".prices-", suffix=".json"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(dumps(data))
        os.chmod(tmp, mode)  # mkstemp makes it 0600
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def refresh(path=PRICES_FILE, text=None, fetcher=fetch, today=None, write=True):
    """Fetch (or take) the page, parse it and, with write, save prices.json. Returns (new data, diff
    lines). Raises PriceError, leaving the file untouched."""
    old = load(path)
    parsed = parse(fetcher() if text is None else text)
    new = build(old, parsed, (today or date.today()).isoformat())
    if write:
        try:
            save(path, new)
        except OSError as e:
            raise PriceError(f"could not write {path}: {e}") from None
    return new, diff(old, new)


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument(
        "--check", action="store_true", help="print the differences without writing; exit 1 if any"
    )
    ap.add_argument(
        "--prices",
        default=PRICES_FILE,
        help="the prices file to update (default: prices.json here)",
    )
    ap.add_argument("--page", help="read the pricing page from this file instead of fetching it")
    a = ap.parse_args()
    try:
        text = None
        if a.page:
            with open(a.page, encoding="utf-8", errors="replace") as fh:
                text = fh.read()
        new, changes = refresh(a.prices, text=text, write=not a.check)
    except (PriceError, OSError) as e:
        print(f"error: {e}; {a.prices} left unchanged", file=sys.stderr)
        return 2
    for line in changes:
        print(line)
    if a.check:
        print(
            f"{len(changes)} difference(s) between {a.prices} and {SOURCE}"
            if changes
            else f"{a.prices} matches {SOURCE}"
        )
        return 1 if changes else 0
    print(
        f"wrote {a.prices}: {len(new['models'])} models, checked {new['checked']}"
        + ("" if changes else ", no price changes")
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
