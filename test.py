#!/usr/bin/env python3
"""
test.py — checks that everything is installed and wired up, then prints a
hands-on checklist to try inside kitty.

    python3 test.py
"""
import json
import os
import py_compile
import re
import shutil
import subprocess
import sys
import tempfile

G = "\033[38;2;166;166;93m"
RED = "\033[38;2;211;48;96m"
Y = "\033[38;2;204;138;62m"
D = "\033[38;2;120;120;120m"
B = "\033[1m"
R = "\033[0m"

HOME = os.path.expanduser("~")
KD = os.path.join(HOME, ".config", "kitty")
KITTEN = "/Applications/kitty.app/Contents/MacOS/kitten"

counts = {"pass": 0, "fail": 0, "warn": 0}


def ok(msg):
    print(f"  {G}✓{R} {msg}")
    counts["pass"] += 1


def bad(msg):
    print(f"  {RED}✗{R} {msg}")
    counts["fail"] += 1


def meh(msg):
    print(f"  {Y}!{R} {msg}")
    counts["warn"] += 1


def sec(msg):
    print()
    print(f"{B}{msg}{R}")


def which(name):
    return shutil.which(name)


def version_at_least(v, minimum):
    def parts(s):
        return [int(p) for p in re.findall(r"\d+", s)]
    return parts(v) >= parts(minimum)


def main():
    sec("Apps")
    ok("Homebrew") if which("brew") else bad("Homebrew missing")
    if os.access(KITTEN, os.X_OK):
        out = subprocess.run([KITTEN, "--version"], capture_output=True, text=True).stdout.strip()
        v = out.split()[1] if out else ""
        if v and version_at_least(v, "0.42.0"):
            ok(f"kitty {v}")
        else:
            meh(f"kitty {v} — the drop-down terminal (⌘⇧Space) needs 0.42+: brew upgrade --cask kitty")
    else:
        bad("kitty not in /Applications")

    font_dirs = [os.path.join(HOME, "Library", "Fonts"), "/Library/Fonts"]
    found_font = False
    for d in font_dirs:
        if os.path.isdir(d) and any("RobotoMono" in f and "Nerd" in f for f in os.listdir(d)):
            found_font = True
            break
    ok("RobotoMono Nerd Font") if found_font else bad(
        "RobotoMono Nerd Font missing: brew install --cask font-roboto-mono-nerd-font"
    )

    sec("Tools")
    for t in ["lazygit", "yazi", "zoxide", "atuin", "delta", "fzf", "rg", "fd", "bat", "eza", "jq", "fx", "glow", "nvim"]:
        ok(t) if which(t) else bad(f"{t} missing (brew install {t})")
    for t in ["stern", "kubectx"]:
        if which(t):
            ok(f"{t} (optional)")

    sec("kitty config")
    files = ["kitty.conf", "keymaps.conf", "ciapre.conf", "tab_bar.py", "keys.py",
             "cheats.txt", "project.py", "diffpick.py", "mark.py", "marks.conf",
             "open-actions.conf", "quick-access-terminal.conf", "claude_statusline.py",
             "kitty_common.py"]
    for f in files:
        ok(f) if os.path.isfile(os.path.join(KD, f)) else bad(f"{f} missing from {KD}")

    themes_dir = os.path.join(KD, "themes")
    n = 0
    if os.path.isdir(themes_dir):
        n = len([f for f in os.listdir(themes_dir) if f.endswith(".conf")])
    ok(f"{n} extra themes for ⌘⇧T") if n >= 10 else meh(f"extra themes missing from {themes_dir}")

    keymaps_path = os.path.join(KD, "keymaps.conf")
    keymaps_content = ""
    if os.path.isfile(keymaps_path):
        with open(keymaps_path) as fh:
            keymaps_content = fh.read()
    if "__HOME__" in keymaps_content:
        bad("keymaps.conf still has __HOME__ placeholders (re-run install.py)")
    else:
        ok("paths filled in")

    maps = re.findall(r"^map (\S+)", keymaps_content, re.MULTILINE)
    seen = set()
    dups = set()
    for m in maps:
        if m in seen:
            dups.add(m)
        seen.add(m)
    if dups:
        bad(f"duplicate shortcuts: {' '.join(sorted(dups))}")
    else:
        ok("no duplicate shortcuts")

    for s in ["keys.py", "project.py", "diffpick.py", "mark.py", "claude_statusline.py"]:
        path = os.path.join(KD, s)
        if not os.access(path, os.X_OK):
            bad(f"{s} not executable (chmod +x)")
        else:
            try:
                py_compile.compile(path, doraise=True)
                ok(f"{s} runs")
            except py_compile.PyCompileError:
                bad(f"{s} has a syntax error")

    keys_path = os.path.join(KD, "keys.py")
    rows = 0
    if os.path.isfile(keys_path):
        out = subprocess.run([sys.executable, keys_path, "list"], capture_output=True, text=True)
        rows = len([l for l in out.stdout.splitlines() if l])
    ok(f"⌘/ help page builds ({rows} entries)") if rows > 50 else bad("⌘/ help page didn't build")

    if which("python3"):
        tab_bar_path = os.path.join(KD, "tab_bar.py")
        if os.path.isfile(tab_bar_path):
            try:
                py_compile.compile(tab_bar_path, doraise=True)
                ok("tab_bar.py compiles")
            except py_compile.PyCompileError:
                bad("tab_bar.py has a syntax error")

    sec("Other settings")
    ok("yazi config") if os.path.isfile(os.path.join(HOME, ".config", "yazi", "yazi.toml")) else bad("yazi config missing")
    lazygit_cfg = os.path.join(HOME, "Library", "Application Support", "lazygit", "config.yml")
    ok("lazygit config (delta pager)") if os.path.isfile(lazygit_cfg) else bad("lazygit config missing")

    def git_config(key):
        out = subprocess.run(["git", "config", "--global", key], capture_output=True, text=True)
        return out.stdout.strip()

    ok("git uses delta") if git_config("core.pager") == "delta" else meh("git isn't using delta (optional)")
    ok("git difftool = kitty diff") if git_config("diff.tool") == "kitty" else meh(
        "git difftool isn't kitty (⌘⇧Y / ⌘⌥Y need it)"
    )

    claude_settings = os.path.join(HOME, ".claude", "settings.json")
    if os.path.isfile(claude_settings):
        try:
            with open(claude_settings) as fh:
                data = json.load(fh)
            cmd = data.get("statusLine", {}).get("command", "")
            if "claude_statusline" in cmd or "claude-statusline" in cmd:
                ok("Claude Code status line")
            else:
                meh("Claude Code status line not set (optional — re-run install.py)")
        except (json.JSONDecodeError, OSError):
            meh("Claude Code status line not set (optional — re-run install.py)")

    zshrc = os.path.join(HOME, ".zshrc")
    zshrc_has_block = False
    if os.path.isfile(zshrc):
        with open(zshrc) as fh:
            zshrc_has_block = "# >>> kitty-tools >>>" in fh.read()
    ok("~/.zshrc block (z, atuin, y, lg, rgk, aliases)") if zshrc_has_block else bad("~/.zshrc block missing")

    sec("Live checks")
    tmp = tempfile.mkdtemp()
    try:
        subprocess.run(["git", "init", "-q"], cwd=tmp, check=True)
        with open(os.path.join(tmp, "f"), "w") as fh:
            fh.write("a\n")
        subprocess.run(["git", "add", "f"], cwd=tmp, check=True)
        subprocess.run(
            ["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "t"],
            cwd=tmp, check=True,
        )
        with open(os.path.join(tmp, "f"), "a") as fh:
            fh.write("b\n")
        diff = subprocess.run(["git", "-c", "core.pager=cat", "diff"], cwd=tmp, capture_output=True)
        delta_result = subprocess.run(
            ["delta", "--paging=never"], input=diff.stdout, capture_output=True
        )
        ok("delta renders a diff") if delta_result.returncode == 0 else bad("delta failed on a test diff")
    except Exception:
        bad("delta failed on a test diff")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    statusline_path = os.path.join(KD, "claude_statusline.py")
    payload = json.dumps({
        "model": {"display_name": "T"},
        "context_window": {"used_percentage": 42},
        "cost": {"total_cost_usd": 0.5},
    })
    if os.path.isfile(statusline_path):
        out = subprocess.run(
            [sys.executable, statusline_path], input=payload, capture_output=True, text=True
        )
        ok("Claude status line renders") if "42%" in out.stdout else bad("Claude status line script failed")
    else:
        bad("Claude status line script failed")

    rg_result = subprocess.run(["rg", "-q", "kitty"], input="hello kitty", text=True)
    ok("ripgrep searches") if rg_result.returncode == 0 else bad("ripgrep failed")

    zoxide_result = subprocess.run(["zoxide", "query", "--list"], capture_output=True)
    ok("zoxide database") if zoxide_result.returncode == 0 else meh("zoxide has no history yet (cd around a bit)")

    print()
    print(f"{B}Result:{R} {G}{counts['pass']} passed{R}  {Y}{counts['warn']} warnings{R}  {RED}{counts['fail']} failed{R}")

    print(f"""
{B}Try these in kitty (after ⌘Q and reopening):{R}
  [ ] ⌘/            shortcut + tool cheat sheet (type to search, Enter copies commands)
  [ ] ⌘↵ / ⌘⇧↵      split right / down · ⌘ + arrows to move · ⌘Z zoom
  [ ] ⌘P            tab picker        [ ] ⌘⇧O   open a repo in a new tab
  [ ] ⌘G            lazygit (press | for side-by-side diff)
  [ ] ⌘Y            yazi (. shows/hides dotfiles)
  [ ] ⌘⌥Y           changed-files picker (enter diff · ctrl-s stage · ctrl-a stage parts)
  [ ] ⌘⇧M           highlight errors/warnings · ⌘⌥M your own word · ⌃⌘M clear
  [ ] ⌘⇧U           pick a URL to open · ⌘⇧C copy a path · ⌘⇧H copy a git hash
  [ ] ⌃⌘↑ / ⌃⌘↓     jump between prompts · ⌘⇧X last output · ⌘⌥A copy everything
  [ ] ⌘⇧Space       drop-down terminal (kitty 0.42+)
  [ ] Ctrl+R        atuin history     [ ] z <folder>   zoxide jump
  [ ] rgk TODO ~/Projects   then click a result → opens nvim at that line
  [ ] sleep 20 in one tab, switch tabs → macOS notification when it finishes
""")

    sys.exit(0 if counts["fail"] == 0 else 1)


if __name__ == "__main__":
    main()
