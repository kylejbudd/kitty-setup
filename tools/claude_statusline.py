#!/usr/bin/env python3
"""
Claude Code status line: model · context bar + % · session $ · 5h limit · git branch
Wired up in ~/.claude/settings.json → "statusLine": "python3 ~/.config/kitty/claude_statusline.py"
"""
import json
import os
import subprocess
import sys
import time

CACHE = os.path.expanduser("~/.cache/claude-statusline")


def main():
    raw = sys.stdin.read()
    os.makedirs(CACHE, exist_ok=True)
    try:
        with open(os.path.join(CACHE, "last.json"), "w") as f:
            f.write(raw)
    except OSError:
        pass

    extra = ""
    if len(sys.argv) > 1:
        try:
            cp = subprocess.run(sys.argv[1:], input=raw, text=True, capture_output=True)
            extra = cp.stdout.strip()
        except Exception:
            extra = ""
    if extra:
        print(extra)

    try:
        data = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        data = {}

    model = (data.get("model") or {}).get("display_name") or "Claude"
    pct = int((data.get("context_window") or {}).get("used_percentage", 0) or 0)
    rate = data.get("rate_limits") or {}
    five = rate.get("five_hour") or {}
    five_pct = int(five.get("used_percentage", -1) if five.get("used_percentage") is not None else -1)
    reset = five.get("resets_at")
    week = rate.get("seven_day") or {}
    week_pct = int(week.get("used_percentage", -1) if week.get("used_percentage") is not None else -1)
    wreset = week.get("resets_at")
    cwd = (data.get("workspace") or {}).get("current_dir") or data.get("cwd") or ""

    E = "\033"
    R = E + "[0m"
    DIM = E + "[90m"
    GRN = E + "[92m"
    ORG = E + "[33m"
    RED = E + "[91m"
    BLU = E + "[94m"

    def color(n):
        if n >= 80:
            return RED
        if n >= 50:
            return ORG
        return GRN

    filled = pct // 10
    bar = "█" * filled + "░" * (10 - filled)

    out = f"{BLU}{model}{R}  {color(pct)}{bar} {pct}%{R} {DIM}ctx{R}"
    if five_pct >= 0:
        out += f"  {color(five_pct)}5h {five_pct}%{R}"
        if isinstance(reset, (int, float)):
            left = reset - time.time()
            if left > 0:
                at = time.strftime("%H:%M", time.localtime(reset))
                out += f" {DIM}↺ {at} ({int(left // 3600)}h{int(left % 3600 // 60):02d}m){R}"
    if week_pct >= 0:
        out += f"  {color(week_pct)}7d {week_pct}%{R}"
        if isinstance(wreset, (int, float)) and wreset > time.time():
            out += f" {DIM}↺ {time.strftime('%a %H:%M', time.localtime(wreset))}{R}"

    branch = git_branch(cwd or ".")
    if not branch and os.path.isfile(os.path.join(cwd or ".", "repos.json")):
        branch = mmdlc_branch(cwd)
    if branch:
        out += f"  {DIM}⎇ {branch}{R}"

    print(out)


def git_branch(d):
    r = subprocess.run(["git", "-C", d, "branch", "--show-current"], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def mmdlc_branch(cwd):
    try:
        repos = json.load(open(os.path.join(cwd, "repos.json")))
    except Exception:
        return ""
    bs = []
    for repo in repos.get("repos", []):
        name = repo.get("name", "")
        p = repo.get("path") or os.path.join(cwd, name)
        if not os.path.isdir(p):
            continue
        b = git_branch(p)
        if b:
            bs.append((name, b))
    if not bs:
        return ""
    branches = {b for _, b in bs}
    if len(branches) == 1:
        return f"{bs[0][1]} ({len(bs)} repos)"
    return " · ".join(f"{n}:{b}" for n, b in bs)


if __name__ == "__main__":
    main()
