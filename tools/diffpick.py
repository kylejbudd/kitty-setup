#!/usr/bin/env python3
"""
diffpick.py — ⌘⌥Y: list your uncommitted changes with git info, preview each,
open one side-by-side in kitty diff, then come back to the list.
  enter   side-by-side diff of that file (q in the diff returns here)
  ctrl-s  stage / unstage that file
  ctrl-a  stage parts (git add -p)       ctrl-r  unstage parts (git reset -p)
  esc     close
"""
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kitty_common import find_kitten, FZF_COLORS, B, Y, G, C, RED, F, D, R, run_fzf  # noqa: E402


def git(*args, cwd=None):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    return r.stdout, r.returncode


def status_rows(cwd):
    out, _ = git("-c", "core.quotepath=off", "status", "--porcelain=v1", "--untracked-files=all", cwd=cwd)
    rows = []
    for line in out.splitlines():
        if not line:
            continue
        x, y_ = line[0], line[1]
        path = line[3:]
        if " -> " in path:
            path = path.split(" -> ")[-1]
        path = path.strip('"')
        if x + y_ == "??":
            icon, state, kind = f"{C}+{R}", f"{C}untracked{R}", "new"
        else:
            if x != " " and y_ != " ":
                icon, state = f"{Y}◐{R}", f"{Y}partly   {R}"
            elif x != " ":
                icon, state = f"{G}●{R}", f"{G}staged   {R}"
            else:
                icon, state = f"{D}○{R}", f"{D}unstaged {R}"
            k = x if x != " " else y_
            kind = {"M": "modified", "A": "added", "D": "deleted", "R": "renamed",
                    "C": "copied", "U": "conflict"}.get(k, k)
        disp = f"{icon} {state}  {F}{kind:<9}{R} {path}"
        rows.append(f"{disp}\t{x}\t{y_}\t{path}")
    return rows


def header(cwd, cols):
    lw = cols * 55 // 100 - 6
    branch_out, rc = git("symbolic-ref", "--short", "-q", "HEAD", cwd=cwd)
    branch = branch_out.strip()
    if not branch:
        h, _ = git("rev-parse", "--short", "HEAD", cwd=cwd)
        branch = f"detached @ {h.strip()}"
    up, rc_up = git("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}", cwd=cwd)
    up = up.strip()
    lines = []

    def wrap(color, text):
        import textwrap
        for part in textwrap.wrap(text, lw) or [""]:
            lines.append(f"{color}{part}{R}")

    wrap(f"{B}{Y}", f"⎇ {branch}")
    if up and rc_up == 0:
        ab, _ = git("rev-list", "--left-right", "--count", f"{up}...HEAD", cwd=cwd)
        parts = ab.split()
        behind, ahead = (parts + ["0", "0"])[:2]
        lines.append(f"{G}↑{ahead} ahead{R}  {RED}↓{behind} behind{R}")
        wrap(D, f"tracking {up}")
    else:
        wrap(D, "not pushed yet (no upstream)")
    last, _ = git("log", "-1", "--format=%h %s · %cr", cwd=cwd)
    wrap(F, f"last: {last.strip()[:200]}")
    st, _ = git("status", "--porcelain=v1", "--untracked-files=all", cwd=cwd)
    lines_st = st.splitlines()
    n_st = sum(1 for l in lines_st if l and l[0] in "MADRCU")
    n_un = sum(1 for l in lines_st if l and len(l) > 1 and l[1] in "MADRCU")
    n_new = sum(1 for l in lines_st if l.startswith("??"))
    lines.append(f"{G}● {n_st} staged{R}  {D}○ {n_un} unstaged{R}  {C}+ {n_new} new{R}  {Y}◐{R}{D}=partly{R}")
    wrap(D, "enter: diff · ctrl-s: stage/unstage file · ctrl-a: stage parts · ctrl-r: unstage parts · "
            "ctrl-/: bigger preview · shift-↑↓: scroll preview · esc: close")
    return "\n".join(lines)


def preview_cmd():
    return ("p={4}; xy={2}{3}\n"
            "w=${FZF_PREVIEW_COLUMNS:-80}\n"
            "show() { if command -v delta >/dev/null; then delta --width=\"$w\"; else cat; fi; }\n"
            "if [ \"$xy\" = \"??\" ]; then git -c core.pager=cat diff --no-index --color=always -- /dev/null \"$p\" | show\n"
            "else git -c core.pager=cat diff HEAD --color=always -- \"$p\" | show; fi")


def main():
    cwd = sys.argv[1] if len(sys.argv) > 1 else "."
    cwd = os.path.abspath(cwd)
    rc_check = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"], cwd=cwd, capture_output=True)
    if rc_check.returncode != 0:
        print("  Not inside a git repo.")
        input()
        return
    if not shutil.which("fzf"):
        print("  Needs fzf (brew install fzf).")
        input()
        return

    try:
        cols = os.get_terminal_size().columns
    except OSError:
        cols = 160

    kitten = find_kitten()
    while True:
        rows = status_rows(cwd)
        if not rows:
            print("  No uncommitted changes.")
            input()
            return
        rc, key, row = run_fzf(rows, prompt="  changed ❯ ", header=header(cwd, cols),
                                preview=preview_cmd(), preview_window="right:45%:wrap",
                                expect=["ctrl-s", "ctrl-a", "ctrl-r", "enter"],
                                extra=["--bind", "ctrl-/:change-preview-window(down,75%,wrap|right,45%,wrap)"])
        if rc not in (0, 1):
            return
        parts = row.split("\t")
        if len(parts) < 4:
            continue
        x, y_, f = parts[1], parts[2], parts[3]

        if key in ("ctrl-a", "ctrl-r"):
            os.system("clear")
            if key == "ctrl-a":
                print(f"{B}{G}Stage parts of {f}{R}")
                if x + y_ == "??":
                    subprocess.run(["git", "add", "-N", "--", f], cwd=cwd)
                cmd = ["git", "add", "-p", "--", f]
            else:
                print(f"{B}{Y}Unstage parts of {f}{R}")
                cmd = ["git", "reset", "-p", "-q", "--", f]
            print(f"{D}For each chunk:  y = yes   n = no   s = split into smaller chunks   e = edit lines by hand")
            print(f"                 a = yes to all rest   d = no to all rest   q = done   ? = help{R}")
            print()
            subprocess.run(cmd, cwd=cwd)
        elif key == "ctrl-s":
            if x + y_ != "??" and x != " ":
                subprocess.run(["git", "restore", "--staged", "--", f], cwd=cwd)
            else:
                subprocess.run(["git", "add", "--", f], cwd=cwd)
        else:
            if x + y_ == "??":
                subprocess.run([kitten, "diff", "/dev/null", f], cwd=cwd)
            else:
                subprocess.run(["git", "difftool", "HEAD", "--", f], cwd=cwd)


if __name__ == "__main__":
    main()
