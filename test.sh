#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────
#  kitty home setup — checks that everything is installed and wired up,
#  then prints a hands-on checklist to try inside kitty.
#    bash test.sh
# ─────────────────────────────────────────────────────────────
G=$'\033[38;2;166;166;93m'; RED=$'\033[38;2;211;48;96m'; Y=$'\033[38;2;204;138;62m'
D=$'\033[38;2;120;120;120m'; B=$'\033[1m'; R=$'\033[0m'
pass=0; fail=0; warn=0
ok()   { echo "  ${G}✓${R} $*"; pass=$((pass+1)); }
bad()  { echo "  ${RED}✗${R} $*"; fail=$((fail+1)); }
meh()  { echo "  ${Y}!${R} $*"; warn=$((warn+1)); }
sec()  { echo; echo "${B}$*${R}"; }
KD="$HOME/.config/kitty"
KITTEN=/Applications/kitty.app/Contents/MacOS/kitten

sec "Apps"
command -v brew >/dev/null && ok "Homebrew" || bad "Homebrew missing"
if [ -x "$KITTEN" ]; then
  v="$("$KITTEN" --version | awk '{print $2}')"
  if [ "$(printf '%s\n0.42.0\n' "$v" | sort -V | head -1)" = "0.42.0" ]; then ok "kitty $v"
  else meh "kitty $v — the drop-down terminal (⌘⇧Space) needs 0.42+: brew upgrade --cask kitty"; fi
else bad "kitty not in /Applications"; fi
if ls "$HOME"/Library/Fonts/RobotoMono*Nerd* /Library/Fonts/RobotoMono*Nerd* >/dev/null 2>&1; then ok "RobotoMono Nerd Font"
else bad "RobotoMono Nerd Font missing: brew install --cask font-roboto-mono-nerd-font"; fi

sec "Tools"
for t in lazygit yazi zoxide atuin delta fzf rg fd bat eza jq fx glow nvim; do
  command -v "$t" >/dev/null && ok "$t" || bad "$t missing (brew install $t)"
done
for t in stern kubectx; do command -v "$t" >/dev/null && ok "$t (optional)" || note=1; done

sec "kitty config"
for f in kitty.conf keymaps.conf ciapre.conf tab_bar.py keys.sh cheats.txt project.sh diffpick.sh mark.sh marks.conf open-actions.conf quick-access-terminal.conf claude-statusline.sh; do
  [ -f "$KD/$f" ] && ok "$f" || bad "$f missing from $KD"
done
n=$(ls "$KD"/themes/*.conf 2>/dev/null | wc -l | tr -d ' '); [ "$n" -ge 10 ] && ok "$n extra themes for ⌘⇧T" || meh "extra themes missing from $KD/themes"
grep -q '__HOME__' "$KD/keymaps.conf" 2>/dev/null && bad "keymaps.conf still has __HOME__ placeholders (re-run install.sh)" || ok "paths filled in"
dups="$(grep -oE '^map [^ ]+' "$KD/keymaps.conf" 2>/dev/null | sort | uniq -d)"
[ -z "$dups" ] && ok "no duplicate shortcuts" || bad "duplicate shortcuts: $dups"
for s in keys.sh project.sh diffpick.sh mark.sh claude-statusline.sh; do
  if [ ! -x "$KD/$s" ]; then bad "$s not executable (chmod +x)"
  elif bash -n "$KD/$s" 2>/dev/null; then ok "$s runs"
  else bad "$s has a syntax error"; fi
done
rows="$(bash "$KD/keys.sh" list 2>/dev/null | wc -l | tr -d ' ')"
[ "${rows:-0}" -gt 50 ] && ok "⌘/ help page builds ($rows entries)" || bad "⌘/ help page didn't build"
if xcode-select -p >/dev/null 2>&1 && command -v python3 >/dev/null; then
  python3 -m py_compile "$KD/tab_bar.py" 2>/dev/null && ok "tab_bar.py compiles" || bad "tab_bar.py has a syntax error"
fi

sec "Other settings"
[ -f "$HOME/.config/yazi/yazi.toml" ] && ok "yazi config" || bad "yazi config missing"
[ -f "$HOME/Library/Application Support/lazygit/config.yml" ] && ok "lazygit config (delta pager)" || bad "lazygit config missing"
[ "$(git config --global core.pager)" = delta ] && ok "git uses delta" || meh "git isn't using delta (optional)"
[ "$(git config --global diff.tool)" = kitty ] && ok "git difftool = kitty diff" || meh "git difftool isn't kitty (⌘⇧Y / ⌘⌥Y need it)"
if [ -f "$HOME/.claude/settings.json" ]; then
  jq -e '.statusLine.command | test("claude-statusline")' "$HOME/.claude/settings.json" >/dev/null 2>&1 \
    && ok "Claude Code status line" || meh "Claude Code status line not set (optional — re-run install.sh)"
fi
grep -q '# >>> kitty-tools >>>' "$HOME/.zshrc" 2>/dev/null && ok "~/.zshrc block (z, atuin, y, lg, rgk, aliases)" || bad "~/.zshrc block missing"

sec "Live checks"
tmp="$(mktemp -d)"; ( cd "$tmp" && git init -q && echo a > f && git add f && git -c user.email=t@t -c user.name=t commit -qm t && echo b >> f
  git -c core.pager=cat diff | delta --paging=never >/dev/null 2>&1 ) && ok "delta renders a diff" || bad "delta failed on a test diff"
rm -rf "$tmp"
echo '{"model":{"display_name":"T"},"context_window":{"used_percentage":42},"cost":{"total_cost_usd":0.5}}' | "$KD/claude-statusline.sh" 2>/dev/null | grep -q '42%' && ok "Claude status line renders" || bad "Claude status line script failed"
echo "hello kitty" | rg -q kitty && ok "ripgrep searches" || bad "ripgrep failed"
zoxide query --list >/dev/null 2>&1 && ok "zoxide database" || meh "zoxide has no history yet (cd around a bit)"

echo
echo "${B}Result:${R} ${G}$pass passed${R}  ${Y}$warn warnings${R}  ${RED}$fail failed${R}"

cat <<EOF

${B}Try these in kitty (after ⌘Q and reopening):${R}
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
EOF
[ "$fail" -eq 0 ]
