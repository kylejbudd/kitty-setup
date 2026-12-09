#!/usr/bin/env python3
"""
mark.py — ⌘⌥M: add a highlighted word to the pane you were in (words stack up).
  mark.py <window-id>          ask for a word + color, add it
  mark.py clear <window-id>    forget this pane's words (used by ⌃⌘M)
kitty allows one highlight set per pane with 3 colors, so this keeps the
pane's word list in a temp file and re-applies all of them each time.
"""
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kitty_common import find_kitten, B, D, R  # noqa: E402

RED = "\033[41m\033[97m"
ORG = "\033[43m\033[30m"
BLU = "\033[44m\033[30m"


def list_path(win):
    return os.path.join(tempfile.gettempdir(), f"kitty-marks-{win}")


def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "clear":
        win = sys.argv[2] if len(sys.argv) > 2 else ""
        try:
            os.remove(list_path(win))
        except FileNotFoundError:
            pass
        return

    win = sys.argv[1] if len(sys.argv) > 1 else ""
    path = list_path(win)
    entries = []
    if os.path.exists(path):
        for line in open(path):
            line = line.strip()
            if not line:
                continue
            c, _, w = line.partition(" ")
            entries.append((c, w))

    print()
    print(f"  {B}Highlight what?{R} {D}(case-insensitive · Enter to cancel){R}")
    if entries:
        print(f"  {D}already highlighted:{R}", end="")
        for c, w in entries:
            color = {"1": RED, "2": ORG}.get(c, BLU)
            print(f" {color} {w} {R}", end="")
        print()
    word = input("  word ❯ ").strip()
    if not word:
        return
    color = input(f"  color: {RED} 1 red {R}  {ORG} 2 orange {R}  {BLU} 3 blue {R}  {D}(Enter = blue){R} ❯ ").strip()
    if color not in ("1", "2", "3"):
        color = "3"

    with open(path, "a") as f:
        f.write(f"{color} {word}\n")

    spec = []
    for line in open(path):
        line = line.strip()
        if not line:
            continue
        c, _, w = line.partition(" ")
        spec += [c, w]

    kitten = find_kitten()
    r = subprocess.run([kitten, "@", "create-marker", "--match", f"id:{win}", "itext", *spec], capture_output=True)
    if r.returncode != 0:
        print("  Couldn't add the highlight.")
        input()


if __name__ == "__main__":
    main()
