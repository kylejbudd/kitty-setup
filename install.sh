#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────
#  kitty home setup — install everything, then run the tests.
#
#    git clone https://github.com/Mr-Takagi/kitty-home-setup.git
#    cd kitty-home-setup && bash install.sh          # asks before each step
#    bash install.sh --yes                            # accept all defaults
#
#  Safe to re-run. Anything it replaces is backed up first.
# ─────────────────────────────────────────────────────────────
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
YES=0; [ "${1:-}" = "--yes" ] && YES=1
STAMP="$(date +%Y%m%d-%H%M%S)"

Y=$'\033[38;2;204;138;62m'; G=$'\033[38;2;166;166;93m'; RED=$'\033[38;2;211;48;96m'
D=$'\033[38;2;120;120;120m'; B=$'\033[1m'; R=$'\033[0m'
step() { echo; echo "${B}${Y}▸ $*${R}"; }
ok()   { echo "  ${G}✓${R} $*"; }
note() { echo "  ${D}$*${R}"; }
ask()  { # ask "question" default(y/n)
  [ "$YES" = 1 ] && { [ "$2" = y ]; return; }
  local hint="[Y/n]"; [ "$2" = n ] && hint="[y/N]"
  read -r -p "  $1 $hint " a; a="${a:-$2}"; [[ "$a" =~ ^[Yy] ]]
}
backup() { [ -e "$1" ] && cp -R "$1" "$1.backup-$STAMP" && note "backed up $1 → $1.backup-$STAMP"; return 0; }

[ "$(uname)" = Darwin ] || { echo "This installer is for macOS."; exit 1; }

# ── 1. Homebrew ─────────────────────────────────────────────
step "Homebrew"
if ! command -v brew >/dev/null; then
  [ -x /opt/homebrew/bin/brew ] && eval "$(/opt/homebrew/bin/brew shellenv)"
  [ -x /usr/local/bin/brew ] && eval "$(/usr/local/bin/brew shellenv)"
fi
if ! command -v brew >/dev/null; then
  if ask "Homebrew isn't installed. Install it now (official installer)?" y; then
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
    eval "$(/opt/homebrew/bin/brew shellenv 2>/dev/null || /usr/local/bin/brew shellenv)"
  else
    echo "Homebrew is required. See https://brew.sh"; exit 1
  fi
fi
ok "brew $(brew --version | head -1 | awk '{print $2}')"
BREW_PREFIX="$(brew --prefix)"

# ── 2. kitty + font ─────────────────────────────────────────
step "kitty and the RobotoMono Nerd Font"
if [ -d /Applications/kitty.app ] && ! brew list --cask kitty >/dev/null 2>&1; then
  note "kitty is installed but not through Homebrew."
  if ask "Let Homebrew take it over (so 'brew upgrade' keeps it current)?" y; then
    brew install --cask --force kitty
  fi
else
  brew list --cask kitty >/dev/null 2>&1 && brew upgrade --cask kitty 2>/dev/null || brew install --cask kitty
fi
brew list --cask font-roboto-mono-nerd-font >/dev/null 2>&1 || brew install --cask font-roboto-mono-nerd-font
ok "kitty $(/Applications/kitty.app/Contents/MacOS/kitten --version 2>/dev/null | awk '{print $2}')"

# ── 3. Command-line tools ───────────────────────────────────
step "Terminal tools"
TOOLS=(lazygit yazi zoxide atuin git-delta fzf ripgrep fd bat eza jq fx glow poppler sevenzip neovim)
note "${TOOLS[*]}"
brew install "${TOOLS[@]}"
if ask "Also install Kubernetes helpers (stern, kubectx)?" n; then brew install stern kubectx; fi

# ── 4. kitty config ─────────────────────────────────────────
step "kitty config → ~/.config/kitty"
KD="$HOME/.config/kitty"
backup "$KD"
mkdir -p "$KD"
for f in kitty.conf keymaps.conf ciapre.conf tab_bar.py keys.sh cheats.txt project.sh diffpick.sh mark.sh marks.conf open-actions.conf quick-access-terminal.conf claude-statusline.sh; do
  cp "$HERE/$f" "$KD/$f"
done
mkdir -p "$KD/themes" && cp "$HERE"/themes/*.conf "$KD/themes/"   # extra themes for ⌘⇧T
sed -i '' "s#__HOME__#$HOME#g" "$KD/keymaps.conf"
# PATH for things launched from kitty
sed -i '' "s#^env PATH=.*#env PATH=$BREW_PREFIX/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin#" "$KD/kitty.conf"
chmod +x "$KD"/*.sh
PROJ="$HOME/Projects"
if [ "$YES" != 1 ]; then
  read -r -p "  Folder with your git repos for the ⌘⇧O project picker [$PROJ]: " p
  [ -n "$p" ] && PROJ="${p/#\~/$HOME}"
fi
sed -i '' "s#^ROOT=.*#ROOT=\"\${PROJECTS_DIR:-$PROJ}\"#" "$KD/project.sh"
ok "installed (projects folder: $PROJ)"

# ── 5. yazi + lazygit config ────────────────────────────────
step "yazi and lazygit settings"
mkdir -p "$HOME/.config/yazi"
backup "$HOME/.config/yazi/yazi.toml"
cp "$HERE/yazi.toml" "$HOME/.config/yazi/yazi.toml"
LGD="$HOME/Library/Application Support/lazygit"
mkdir -p "$LGD"
backup "$LGD/config.yml"
cp "$HERE/lazygit.yml" "$LGD/config.yml"
ok "yazi shows hidden files · lazygit uses delta (press | for side-by-side)"

# ── 6. git ──────────────────────────────────────────────────
step "git: delta for diffs, kitty for side-by-side difftool"
if ask "Update your global git config?" y; then
  KITTEN=/Applications/kitty.app/Contents/MacOS/kitten
  git config --global diff.tool kitty
  git config --global difftool.prompt false
  git config --global difftool.trustExitCode true
  git config --global difftool.kitty.cmd "\"$KITTEN\" diff \"\$LOCAL\" \"\$REMOTE\""
  git config --global core.pager delta
  git config --global interactive.diffFilter "delta --color-only"
  git config --global delta.navigate true
  git config --global delta.line-numbers true
  git config --global delta.syntax-theme "Monokai Extended"
  git config --global merge.conflictStyle zdiff3
  ok "git configured"
fi

# ── 7. zsh ──────────────────────────────────────────────────
step "Shell setup in ~/.zshrc"
ZRC="$HOME/.zshrc"; touch "$ZRC"
if grep -q '# >>> kitty-tools >>>' "$ZRC"; then
  ok "already there"
else
  backup "$ZRC"
  cat >> "$ZRC" <<'ZSH'

# >>> kitty-tools >>>  (added by kitty-home-setup/install.sh)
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
# <<< kitty-tools <<<
ZSH
  ok "added"
fi
if ask "Import your existing shell history into atuin?" y; then atuin import auto || true; fi

# ── 8. Claude Code status line ──────────────────────────────
step "Claude Code status line (model · context % · cost · git branch)"
if command -v claude >/dev/null || [ -d "$HOME/.claude" ]; then
  if ask "Show the kitty status line in Claude Code?" y; then
    mkdir -p "$HOME/.claude"; CS="$HOME/.claude/settings.json"
    [ -f "$CS" ] || echo '{}' > "$CS"
    backup "$CS"
    jq '.statusLine = {"type":"command","command":"~/.config/kitty/claude-statusline.sh"}' "$CS" > "$CS.tmp" && mv "$CS.tmp" "$CS"
    ok "set — restart Claude Code to see it"
  fi
else
  note "Claude Code not found — skipped (re-run install.sh after installing it)"
fi

# ── 9. Test ─────────────────────────────────────────────────
step "Running tests"
bash "$HERE/test.sh" || true

echo
echo "${B}${G}Done.${R} Next:"
echo "  1. Quit and reopen kitty (⌘Q) so it loads the new config."
echo "  2. Press ⌘/ in kitty for every shortcut and tool tip."
echo "  3. Drop-down terminal from any app: System Settings → Keyboard → Keyboard Shortcuts"
echo "     → Services → General → \"Quick access to kitty\" (or ⌘⇧Space inside kitty)."
echo "  4. Allow kitty notifications when macOS asks (finished-command alerts)."
echo "  ${D}Run the checks again any time: bash test.sh${R}"
