#!/usr/bin/env python3
"""
keys.py — kitty shortcut browser + manager

  ⌘/   browse every shortcut in keymaps.conf (search as you type)
         enter   edit the selected shortcut in $EDITOR
         ctrl-a  add a new shortcut
         ctrl-d  delete the selected shortcut
         esc     close
  ⌘⌥/  jump straight to "add a shortcut"

Uses fzf when it's installed and falls back to a plain list when it isn't.
"""
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kitty_common import find_kitten, FZF_COLORS, B, Y, G, C, F, D, R, run_fzf  # noqa: E402

DIR = os.path.dirname(os.path.abspath(__file__))
KEYMAPS = os.environ.get("KITTY_KEYMAPS", os.path.join(DIR, "keymaps.conf"))
CHEATS = os.path.join(DIR, "cheats.txt")

try:
    COLS = int(subprocess.run(["stty", "size"], stdin=open("/dev/tty"), capture_output=True, text=True)
               .stdout.split()[1])
except Exception:
    COLS = int(os.environ.get("COLUMNS", 140))
DW = 60 if COLS >= 130 else COLS * 45 // 100
KW = COLS - DW - 30
KW = max(22, min(64, KW))

SYM = {"cmd": "⌘", "super": "⌘", "command": "⌘", "shift": "⇧", "alt": "⌥", "opt": "⌥", "option": "⌥",
       "ctrl": "⌃", "control": "⌃", "left": "←", "right": "→", "up": "↑", "down": "↓",
       "enter": "↵", "return": "↵", "backspace": "⌫", "delete": "⌦", "tab": "⇥"}
WORD = {"equal": "=", "minus": "-", "plus": "+", "slash": "/", "backslash": "\\", "comma": ",",
        "period": ".", "grave": "`", "semicolon": ";", "apostrophe": "'", "escape": "Esc", "esc": "Esc",
        "space": "Space", "page_up": "PgUp", "page_down": "PgDn", "home": "Home", "end": "End"}


def pretty(k):
    out, w = "", 0
    for s, seq in enumerate(k.split(">")):
        if s:
            out += " › "; w += 3
        for part in seq.split("+"):
            lo = part.lower()
            if lo in SYM:
                out += SYM[lo]; w += 1
            elif lo in WORD:
                out += WORD[lo]; w += len(WORD[lo])
            elif re.match(r"^f\d+$", lo):
                out += lo.upper(); w += len(lo)
            elif len(part) == 1:
                out += part.upper(); w += 1
            else:
                out += part; w += len(part)
    return out, w


def dw(s):
    return len(re.sub(r"[\u0080-¿]", "", s))


def cut(s, n):
    if dw(s) <= n:
        return s
    x = s[: n - 1]
    while dw(x) > n - 1:
        x = x[:-1]
    return x + "…"


def parse_keymaps():
    """Returns list of (display, lineno, action, rawkeys, section)."""
    rows = []
    sec, desc = "General", ""
    lines = open(KEYMAPS).read().splitlines()
    for i, raw in enumerate(lines, 1):
        if raw.startswith("## "):
            sec = raw[3:].strip(); desc = ""; continue
        if raw.startswith("#:"):
            desc = raw[2:].strip(); continue
        m = re.match(r"^\s*map\s+(.*)$", raw)
        if m:
            line = m.group(1)
            while line.startswith("--"):
                parts = line.split(None, 1)
                if "=" in parts[0]:
                    line = parts[1] if len(parts) > 1 else ""
                else:
                    parts = line.split(None, 2)
                    line = parts[2] if len(parts) > 2 else ""
            toks = line.split(None, 1)
            keys = toks[0] if toks else ""
            act = toks[1] if len(toks) > 1 else ""
            p, w = pretty(keys)
            d = cut(desc if desc else act, DW)
            disp = f"  {Y}{p}{R}" + " " * max(0, KW - w) + f"  {F}{d}{R}" + " " * max(0, DW + 2 - dw(d)) + f"{D}{sec}{R}"
            rows.append((disp, i, act, keys, sec, f"map {keys} {act}"))
            desc = ""
            continue
        if raw.strip() == "":
            desc = ""
    return rows


def sections():
    out = []
    for line in open(KEYMAPS):
        if line.startswith("## "):
            out.append(line[3:].strip())
    return out


def parse_cheats():
    if not os.path.exists(CHEATS):
        return []
    rows = []
    sec = "Tools"
    for i, raw in enumerate(open(CHEATS).read().splitlines(), 1):
        if raw.startswith("## "):
            sec = raw[3:].strip(); continue
        if raw.startswith("#") or raw.strip() == "":
            continue
        if " | " not in raw:
            continue
        k, d = raw.split(" | ", 1)
        is_cmd = k.startswith("$ ")
        if is_cmd:
            k = k[2:]
        shown = cut(k, KW)
        dd = cut(d, DW)
        col = C if is_cmd else Y
        disp = f"  {col}{shown}{R}" + " " * max(0, KW - dw(shown)) + f"  {F}{dd}{R}" + " " * max(0, DW + 2 - dw(dd)) + f"{D}{sec}{R}"
        prev = f"$ {k}   (enter copies it)" if is_cmd else f"{k}  —  {d}"
        rows.append((disp, f"c{i}", k if is_cmd else "", k, sec, prev))
    return rows


def all_rows():
    return parse_keymaps() + parse_cheats()


def delete_line(n):
    lines = open(KEYMAPS).read().splitlines()
    skip = n - 1 if n > 1 and lines[n - 2].startswith("#:") else n
    out = [l for i, l in enumerate(lines, 1) if i < skip or i > n]
    open(KEYMAPS, "w").write("\n".join(out) + "\n")


def insert_map(keys, action, desc, sec):
    lines = open(KEYMAPS).read().splitlines()
    target = None
    insec = False
    for i, line in enumerate(lines, 1):
        if line.startswith("## "):
            insec = (line[3:].strip() == sec)
            if insec:
                target = i
            continue
        if insec and re.match(r"^\s*map\s", line):
            target = i
    out = []
    if target:
        for i, line in enumerate(lines, 1):
            out.append(line)
            if i == target:
                out.append(f"#: {desc}")
                out.append(f"map {keys} {action}")
    else:
        out = lines + ["", f"## {sec}", f"#: {desc}", f"map {keys} {action}"]
    open(KEYMAPS, "w").write("\n".join(out) + "\n")


def reload_kitty():
    kitten = find_kitten()
    r = subprocess.run([kitten, "@", "load-config"], capture_output=True)
    if r.returncode == 0:
        print(f"{G}✓ kitty reloaded — the shortcut is live.{R}")
    else:
        print(f"{Y}Saved. Press ⌘⇧R to reload kitty.{R}")


def pause():
    print(f"{D}press any key…{R}", end="", flush=True)
    import termios, tty
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        sys.stdin.read(1)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
    print()


def add_shortcut():
    os.system("clear")
    print(f"{B}{C}  ＋ Add a kitty shortcut{R}")
    print()
    print(f"{F}  Key format:{R} modifiers joined with {Y}+{R}   e.g. {Y}cmd+shift+k{R}, {Y}ctrl+alt+p{R}, {Y}cmd+f1{R}")
    print(f"{D}  modifiers: cmd  shift  alt  ctrl   ·   symbols: slash comma equal minus [ ]{R}")
    print(f"{D}  Not sure of a key's name? Press ⌘⇧K in another tab to see it{R}")
    print()
    existing_keys = {r[3]: (r[1], r[2]) for r in parse_keymaps()}
    while True:
        keys = input("  Shortcut ❯ ").strip()
        keys = re.sub(r"\s+", "", keys)
        if not keys:
            print(f"  {D}cancelled{R}"); return False
        if keys.startswith("#"):
            print(f"  {Y}That doesn't look like a key combo, try again.{R}"); continue
        if keys in existing_keys:
            ln, act = existing_keys[keys]
            print(f"  {Y}⚠ {keys} is already mapped to:{R} {act}")
            choice = input("  Replace it? [y/N] ").strip().lower()
            if choice == "y":
                delete_line(ln); break
            continue
        break

    print()
    print(f"{F}  What should it do?{R} {D}(any kitty action — https://sw.kovidgoyal.net/kitty/actions/){R}")
    print(f"{D}    launch --type=tab --tab-title=htop htop     open htop in a new tab")
    print(f"    launch --location=vsplit --cwd=current       split right in the same folder")
    print(f"    send_text all git status\\r                   type and run a command")
    print(f"    goto_tab 3  ·  next_layout  ·  toggle_fullscreen  ·  kitten my_kitten.py{R}")
    action = input("  Action ❯ ").strip()
    if not action:
        print(f"  {D}cancelled{R}"); return False

    desc = input("  Description (what shows in ⌘/) ❯ ").strip() or action

    print()
    print(f"{F}  Section:{R}")
    names = sections()
    for i, s in enumerate(names, 1):
        print(f"    {Y}{i}{R}) {s}")
    choice = input("  Pick a number or type a new section name ❯ ").strip()
    if choice.isdigit() and 1 <= int(choice) <= len(names):
        sec = names[int(choice) - 1]
    elif choice:
        sec = choice
    else:
        sec = "Custom"

    insert_map(keys, action, desc, sec)
    print()
    print(f"  {G}✓ Added{R}  {Y}{keys}{R} → {action}  {D}[{sec}]{R}")
    reload_kitty()
    return True


def edit_at(lineno):
    ed = os.environ.get("VISUAL") or os.environ.get("EDITOR")
    if not ed:
        for e in ("nvim", "vim", "nano"):
            if shutil.which(e):
                ed = e; break
    if not ed:
        ed = "vi"
    if any(x in ed for x in ("code", "cursor", "zed", "subl")):
        subprocess.run([ed, "--wait", KEYMAPS])
    else:
        subprocess.run([ed, f"+{lineno}", KEYMAPS])
    reload_kitty()
    import time; time.sleep(0.6)


def browse_fzf():
    header = "enter: edit shortcut / copy command · ctrl-a: add · ctrl-d: delete · ctrl-e: edit cheats · esc: close"
    while True:
        rows = [r[0] + f"\t{r[1]}\t{r[2]}\t{r[3]}\t{r[4]}\t{r[5]}" for r in all_rows()]
        rc, key, row = run_fzf(rows, prompt="  ⌨  ", header=header, no_sort=True, with_nth="1",
                                preview='printf "%s" {6}', preview_window="down:2:wrap",
                                expect=["ctrl-a", "ctrl-d", "ctrl-e", "enter"])
        if rc not in (0, 1):
            return
        parts = row.split("\t")
        ln = parts[1] if len(parts) > 1 else ""
        cmd = parts[2] if len(parts) > 2 else ""
        act = parts[3] if len(parts) > 3 else ""
        if key == "ctrl-a":
            add_shortcut(); pause()
        elif key == "ctrl-e":
            global KEYMAPS
            save = KEYMAPS
            KEYMAPS = CHEATS
            edit_at(int(ln[1:]) if ln.startswith("c") else 1)
            KEYMAPS = save
        elif key == "ctrl-d":
            if not ln:
                continue
            if ln.startswith("c"):
                print(f"  {Y}That's a cheat-sheet entry — use ctrl-e to edit cheats.txt.{R}")
                import time; time.sleep(1.2); continue
            c = input(f"  Delete {act}? [y/N] ").strip().lower()
            if c == "y":
                delete_line(int(ln)); reload_kitty()
                import time; time.sleep(0.6)
        else:  # enter or ""
            if not ln:
                continue
            if ln.startswith("c"):
                if cmd:
                    subprocess.run(["pbcopy"], input=cmd, text=True)
                    print(f"  {G}✓ Copied:{R} {cmd}")
                    import time; time.sleep(0.9)
            else:
                edit_at(int(ln))


def browse_plain():
    last = ""
    while True:
        os.system("clear")
        print(f"{B}{C}  kitty shortcuts{R}   {D}(install fzf for search: brew install fzf){R}")
        for r in all_rows():
            if r[4] != last:
                print(); print(f"  {B}{G}{r[4]}{R}"); last = r[4]
            print(r[0])
        print()
        c = input(f"  {Y}a{R} add · {Y}e{R} edit file · {Y}q{R} quit ").strip().lower()
        if c == "a":
            add_shortcut(); pause()
        elif c == "e":
            edit_at(1)
        else:
            return


def main():
    if not os.path.exists(KEYMAPS):
        print(f"No keymaps file at {KEYMAPS}")
        pause()
        sys.exit(1)
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "add":
        add_shortcut(); pause()
    elif arg == "list":
        for r in all_rows():
            print(r[0])
    elif arg == "showkey":
        kitten = find_kitten()
        os.system("clear")
        print(f"{B}{C}  Press any key combo to see its kitty name.{R}  {D}Ctrl+C to close.{R}")
        print(f"{D}  (Combos already mapped in kitty run their shortcut instead of showing here.){R}")
        print()
        os.execvp(kitten, [kitten, "show_key", "-m", "kitty"])
    else:
        if shutil.which("fzf"):
            browse_fzf()
        else:
            browse_plain()


if __name__ == "__main__":
    main()
