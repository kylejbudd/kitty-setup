#!/usr/bin/env python3
"""
install.py — kitty home setup: install everything, then run the tests.

    git clone https://github.com/Mr-Takagi/kitty-setup.git
    cd kitty-setup && python3 install.py          # asks before each step
    python3 install.py --yes                      # accept all defaults

Safe to re-run. Anything it replaces is backed up first.
"""
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
YES = "--yes" in sys.argv[1:]
STAMP = datetime.now().strftime("%Y%m%d-%H%M%S")
HOME = os.path.expanduser("~")

Y = "\033[38;2;204;138;62m"
G = "\033[38;2;166;166;93m"
RED = "\033[38;2;211;48;96m"
D = "\033[38;2;120;120;120m"
B = "\033[1m"
R = "\033[0m"


def step(msg):
    print()
    print(f"{B}{Y}▸ {msg}{R}")


def ok(msg):
    print(f"  {G}✓{R} {msg}")


def note(msg):
    print(f"  {D}{msg}{R}")


def ask(question, default="y"):
    if YES:
        return default == "y"
    hint = "[Y/n]" if default != "n" else "[y/N]"
    a = input(f"  {question} {hint} ").strip() or default
    return a[:1].lower() == "y"


def backup(path):
    if os.path.exists(path):
        dest = f"{path}.backup-{STAMP}"
        if os.path.isdir(path):
            shutil.copytree(path, dest)
        else:
            shutil.copy2(path, dest)
        note(f"backed up {path} → {dest}")


def run(cmd, **kw):
    return subprocess.run(cmd, **kw)


def which(name):
    return shutil.which(name)


def brew(*args):
    return subprocess.run(["brew", *args])


def brew_ok(*args):
    return subprocess.run(["brew", *args], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0


def main():
    if platform.system() != "Darwin":
        print("This installer is for macOS.")
        sys.exit(1)

    # ── 1. Homebrew ─────────────────────────────────────────
    step("Homebrew")
    if not which("brew"):
        for candidate in ("/opt/homebrew/bin/brew", "/usr/local/bin/brew"):
            if os.path.exists(candidate):
                prefix_bin = os.path.dirname(candidate)
                os.environ["PATH"] = prefix_bin + os.pathsep + os.environ.get("PATH", "")
    if not which("brew"):
        if ask("Homebrew isn't installed. Install it now (official installer)?", "y"):
            subprocess.run(
                ["/bin/bash", "-c",
                 '$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)'],
                check=True,
            )
            for candidate in ("/opt/homebrew/bin/brew", "/usr/local/bin/brew"):
                if os.path.exists(candidate):
                    os.environ["PATH"] = os.path.dirname(candidate) + os.pathsep + os.environ.get("PATH", "")
        else:
            print("Homebrew is required. See https://brew.sh")
            sys.exit(1)
    brew_version = subprocess.run(["brew", "--version"], capture_output=True, text=True).stdout.splitlines()[0]
    ok(f"brew {brew_version.split()[1]}")
    brew_prefix = subprocess.run(["brew", "--prefix"], capture_output=True, text=True).stdout.strip()

    # ── 2. kitty + font ──────────────────────────────────────
    step("kitty and the RobotoMono Nerd Font")
    kitty_app = "/Applications/kitty.app"
    if os.path.isdir(kitty_app) and not brew_ok("list", "--cask", "kitty"):
        note("kitty is installed but not through Homebrew.")
        if ask("Let Homebrew take it over (so 'brew upgrade' keeps it current)?", "y"):
            brew("install", "--cask", "--force", "kitty")
    else:
        if brew_ok("list", "--cask", "kitty"):
            subprocess.run(["brew", "upgrade", "--cask", "kitty"], stderr=subprocess.DEVNULL)
        else:
            brew("install", "--cask", "kitty")
    if not brew_ok("list", "--cask", "font-roboto-mono-nerd-font"):
        brew("install", "--cask", "font-roboto-mono-nerd-font")
    kitten_bin = f"{kitty_app}/Contents/MacOS/kitten"
    ver = subprocess.run([kitten_bin, "--version"], capture_output=True, text=True).stdout.strip()
    ok(f"kitty {ver.split()[1] if ver else ''}")

    # ── 3. Command-line tools ────────────────────────────────
    step("Terminal tools")
    tools = ["lazygit", "yazi", "zoxide", "atuin", "git-delta", "fzf", "ripgrep", "fd",
             "bat", "eza", "jq", "fx", "glow", "poppler", "sevenzip", "neovim"]
    note(" ".join(tools))
    subprocess.run(["brew", "install", *tools], check=True)
    if ask("Also install Kubernetes helpers (stern, kubectx)?", "n"):
        subprocess.run(["brew", "install", "stern", "kubectx"])

    # ── 4. kitty config ──────────────────────────────────────
    step("kitty config → ~/.config/kitty")
    kd = os.path.join(HOME, ".config", "kitty")
    backup(kd)
    os.makedirs(kd, exist_ok=True)
    # repo layout: kitty/ (configs + tab_bar.py + cheats.txt + themes/),
    # tools/ (the .py scripts). Everything still installs flat into
    # ~/.config/kitty, same as before the repo was split into folders.
    kitty_files = ["kitty.conf", "keymaps.conf", "ciapre.conf", "tab_bar.py",
                   "cheats.txt", "marks.conf", "open-actions.conf",
                   "quick-access-terminal.conf"]
    tool_files = ["keys.py", "project.py", "diffpick.py", "mark.py",
                  "claude_statusline.py", "kitty_common.py"]
    for f in kitty_files:
        shutil.copy2(os.path.join(HERE, "kitty", f), os.path.join(kd, f))
    for f in tool_files:
        shutil.copy2(os.path.join(HERE, "tools", f), os.path.join(kd, f))
    themes_dir = os.path.join(kd, "themes")
    os.makedirs(themes_dir, exist_ok=True)
    src_themes = os.path.join(HERE, "kitty", "themes")
    for f in os.listdir(src_themes):
        if f.endswith(".conf"):
            shutil.copy2(os.path.join(src_themes, f), os.path.join(themes_dir, f))

    keymaps_path = os.path.join(kd, "keymaps.conf")
    with open(keymaps_path) as fh:
        content = fh.read()
    content = content.replace("__HOME__", HOME)
    with open(keymaps_path, "w") as fh:
        fh.write(content)

    kitty_conf_path = os.path.join(kd, "kitty.conf")
    with open(kitty_conf_path) as fh:
        lines = fh.readlines()
    new_path = f"{brew_prefix}/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
    for i, line in enumerate(lines):
        if line.startswith("env PATH="):
            lines[i] = f"env PATH={new_path}\n"
    with open(kitty_conf_path, "w") as fh:
        fh.writelines(lines)

    for f in ("keys.py", "project.py", "diffpick.py", "mark.py", "claude_statusline.py"):
        path = os.path.join(kd, f)
        os.chmod(path, os.stat(path).st_mode | 0o111)

    proj = os.path.join(HOME, "Projects")
    if not YES:
        p = input(f"  Folder with your git repos for the ⌘⇧O project picker [{proj}]: ").strip()
        if p:
            proj = os.path.expanduser(p)
    # project.py reads PROJECTS_DIR at runtime (falls back to ~/Projects), so a
    # non-default folder is recorded as an exported env var in ~/.zshrc below
    # instead of being baked into the script.
    ok(f"installed (projects folder: {proj})")

    # ── 5. yazi + lazygit config ─────────────────────────────
    step("yazi and lazygit settings")
    yazi_dir = os.path.join(HOME, ".config", "yazi")
    os.makedirs(yazi_dir, exist_ok=True)
    yazi_toml = os.path.join(yazi_dir, "yazi.toml")
    backup(yazi_toml)
    shutil.copy2(os.path.join(HERE, "external", "yazi.toml"), yazi_toml)
    lgd = os.path.join(HOME, "Library", "Application Support", "lazygit")
    os.makedirs(lgd, exist_ok=True)
    lazygit_yml = os.path.join(lgd, "config.yml")
    backup(lazygit_yml)
    shutil.copy2(os.path.join(HERE, "external", "lazygit.yml"), lazygit_yml)
    ok("yazi shows hidden files · lazygit uses delta (press | for side-by-side)")

    # ── 6. git ────────────────────────────────────────────────
    step("git: delta for diffs, kitty for side-by-side difftool")
    if ask("Update your global git config?", "y"):
        kitten = f"{kitty_app}/Contents/MacOS/kitten"
        gitcfg = [
            ("diff.tool", "kitty"),
            ("difftool.prompt", "false"),
            ("difftool.trustExitCode", "true"),
            ("difftool.kitty.cmd", f'"{kitten}" diff "$LOCAL" "$REMOTE"'),
            ("core.pager", "delta"),
            ("interactive.diffFilter", "delta --color-only"),
            ("delta.navigate", "true"),
            ("delta.line-numbers", "true"),
            ("delta.syntax-theme", "Monokai Extended"),
            ("merge.conflictStyle", "zdiff3"),
        ]
        for key, value in gitcfg:
            subprocess.run(["git", "config", "--global", key, value], check=True)
        ok("git configured")

    # ── 7. zsh ────────────────────────────────────────────────
    step("Shell setup in ~/.zshrc")
    zrc = os.path.join(HOME, ".zshrc")
    if not os.path.exists(zrc):
        open(zrc, "a").close()
    with open(zrc) as fh:
        zrc_content = fh.read()
    if "# >>> kitty-tools >>>" in zrc_content:
        ok("already there")
    else:
        backup(zrc)
        block = """
# >>> kitty-tools >>>  (added by kitty-setup/install.py)
command -v zoxide >/dev/null && eval "$(zoxide init zsh)"                 # z <dir>, zi = fuzzy
command -v atuin  >/dev/null && eval "$(atuin init zsh --disable-up-arrow)" # Ctrl+R history
# y = yazi, and cd into wherever you were when you quit
y() {
  local tmp cwd; tmp="$(mktemp -t yazi-cwd.XXXXXX)"
  yazi "$@" --cwd-file="$tmp"
  IFS= read -r -d '' cwd < "$tmp"
  [ -n "$cwd" ] && [ "$cwd" != "$PWD" ] && builtin cd -- "$cwd"
  rm -f -- "$tmp"
}
alias lg='lazygit'
alias rgk='kitten hyperlinked-grep'   # ripgrep with clickable results → opens nvim at the line
alias ls='eza --icons=auto' ll='eza -la --icons=auto --git' lt='eza --tree --level=2 --icons=auto'
alias cat='bat --paging=never --style=plain'
"""
        if proj != os.path.join(HOME, "Projects"):
            block += f'export PROJECTS_DIR="{proj}"\n'
        block += "# <<< kitty-tools <<<\n"
        with open(zrc, "a") as fh:
            fh.write(block)
        ok("added")
    if ask("Import your existing shell history into atuin?", "y"):
        subprocess.run(["atuin", "import", "auto"], stderr=subprocess.DEVNULL)

    # ── 8. Claude Code status line ───────────────────────────
    step("Claude Code status line (model · context % · cost · git branch)")
    if which("claude") or os.path.isdir(os.path.join(HOME, ".claude")):
        if ask("Show the kitty status line in Claude Code?", "y"):
            claude_dir = os.path.join(HOME, ".claude")
            os.makedirs(claude_dir, exist_ok=True)
            cs = os.path.join(claude_dir, "settings.json")
            if not os.path.exists(cs):
                with open(cs, "w") as fh:
                    fh.write("{}")
            backup(cs)
            subprocess.run(
                ["jq", '.statusLine = {"type":"command","command":"~/.config/kitty/claude_statusline.py"}',
                 cs],
                stdout=open(cs + ".tmp", "w"), check=True,
            )
            os.replace(cs + ".tmp", cs)
            ok("set — restart Claude Code to see it")
    else:
        note("Claude Code not found — skipped (re-run install.py after installing it)")

    # ── 9. Test ───────────────────────────────────────────────
    step("Running tests")
    subprocess.run([sys.executable, os.path.join(HERE, "test.py")])

    print()
    print(f"{B}{G}Done.{R} Next:")
    print("  1. Quit and reopen kitty (⌘Q) so it loads the new config.")
    print("  2. Press ⌘/ in kitty for every shortcut and tool tip.")
    print("  3. Drop-down terminal from any app: System Settings → Keyboard → Keyboard Shortcuts")
    print('     → Services → General → "Quick access to kitty" (or ⌘⇧Space inside kitty).')
    print("  4. Allow kitty notifications when macOS asks (finished-command alerts).")
    print(f"  {D}Run the checks again any time: python3 test.py{R}")


if __name__ == "__main__":
    main()
