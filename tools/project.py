#!/usr/bin/env python3
"""
project.py — pick a project under ~/Projects and open it in a new named tab.
Bound to ⌘⇧O in keymaps.conf. Lists:
  ● git repos (any depth up to 4, including worktrees/submodules)
  ○ plain folders at the top level that aren't git repos (local projects)
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kitty_common import find_kitten, FZF_COLORS, G, D, R  # noqa: E402

ROOT = os.environ.get("PROJECTS_DIR", os.path.expanduser("~/Projects"))


def find_repos():
    repos = []
    for dirpath, dirnames, _ in os.walk(ROOT):
        depth = dirpath[len(ROOT):].count(os.sep)
        if depth >= 4:
            dirnames[:] = []
            continue
        if ".git" in dirnames:
            repos.append(dirpath)
            dirnames.remove(".git")
    return sorted(repos)


def list_rows():
    repos = find_repos()
    rows = []
    for d in repos:
        rel = os.path.relpath(d, ROOT)
        rows.append((f"{G}● {rel}{R}", rel, "git"))
    repo_set = set(repos)
    repo_children = {os.path.dirname(r) for r in repos}
    for name in sorted(os.listdir(ROOT)):
        d = os.path.join(ROOT, name)
        if not os.path.isdir(d) or d in repo_set:
            continue
        if any(r.startswith(d + os.sep) for r in repos):
            continue
        rows.append((f"{D}○ {name}  {D}local{R}", name, "local"))
    return rows


def main():
    if not os.path.isdir(ROOT):
        print(f"No {ROOT} folder")
        input()
        sys.exit(1)

    rows = list_rows()
    pick = None
    if subprocess_fzf_available():
        lines = [f"{disp}\t{rel}" for disp, rel, _ in rows]
        out = subprocess.run(
            ["fzf", "--ansi", "--layout=reverse", "--border", "--prompt=  📁 ",
             "--delimiter=\t", "--with-nth=1",
             "--header=enter: open in new tab · esc: cancel   (● git repo · ○ local folder)",
             f"--preview=cd '{ROOT}'/{{2}} 2>/dev/null && {{ git log --oneline -8 --color=always 2>/dev/null || ls -la; }}",
             "--preview-window=down:9", f"--color={FZF_COLORS}"],
            input="\n".join(lines), text=True, capture_output=True)
        picked = out.stdout.strip()
        if picked and "\t" in picked:
            pick = picked.split("\t")[1]
    else:
        for i, (disp, rel, _) in enumerate(rows, 1):
            print(f"  {i:2d}) {rel}")
        n = input("  Open which? ").strip()
        if n.isdigit() and 1 <= int(n) <= len(rows):
            pick = rows[int(n) - 1][1]

    if not pick:
        return
    kitten = find_kitten()
    subprocess.run([kitten, "@", "launch", "--type=tab", f"--cwd={os.path.join(ROOT, pick)}",
                     f"--tab-title={os.path.basename(pick)}"], stdout=subprocess.DEVNULL)


def subprocess_fzf_available():
    import shutil
    return shutil.which("fzf") is not None


if __name__ == "__main__":
    main()
