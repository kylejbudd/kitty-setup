#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────
#  keys.sh — kitty shortcut browser + manager
#
#  ⌘/   browse every shortcut in keymaps.conf (search as you type)
#         enter   edit the selected shortcut in $EDITOR
#         ctrl-a  add a new shortcut
#         ctrl-d  delete the selected shortcut
#         esc     close
#  ⌘⌥/  jump straight to "add a shortcut"
#
#  Works with macOS's bash 3.2 and BSD awk. Uses fzf when it's
#  installed and falls back to a plain list when it isn't.
# ─────────────────────────────────────────────────────────────

set -u
DIR="$(cd "$(dirname "$0")" && pwd)"
KEYMAPS="${KITTY_KEYMAPS:-$DIR/keymaps.conf}"

# Column widths scale with the window: key column, then description, then section.
COLS="$(stty size 2>/dev/null </dev/tty | awk '{print $2}')"   # real window width
[ -z "$COLS" ] && COLS="${COLUMNS:-$( { tput cols 2>/dev/tty; } 2>/dev/null )}"
[ -z "$COLS" ] && COLS=140
DW=60                              # descriptions are rarely longer than this
[ "$COLS" -lt 130 ] && DW=$(( COLS * 45 / 100 ))
KW=$(( COLS - DW - 30 ))           # the rest goes to keys/commands (~20 for section + borders)
[ "$KW" -lt 22 ] && KW=22
[ "$KW" -gt 64 ] && KW=64

# Ciapre colors
Y=$'\033[38;2;204;138;62m'   # orange
G=$'\033[38;2;166;166;93m'   # green
C=$'\033[38;2;47;151;198m'   # blue
F=$'\033[38;2;173;163;122m'  # foreground
D=$'\033[38;2;100;100;100m'  # dim
B=$'\033[1m'; R=$'\033[0m'

# ── helpers ──────────────────────────────────────────────────
find_kitten() {
  if command -v kitten >/dev/null 2>&1; then echo kitten; return; fi
  for p in /Applications/kitty.app/Contents/MacOS/kitten \
           "$HOME/Applications/kitty.app/Contents/MacOS/kitten"; do
    [ -x "$p" ] && { echo "$p"; return; }
  done
}

reload_kitty() {
  local k; k="$(find_kitten)"
  if [ -n "$k" ] && "$k" @ load-config >/dev/null 2>&1; then
    echo "${G}✓ kitty reloaded — the shortcut is live.${R}"
  else
    echo "${Y}Saved. Press ⌘⇧R to reload kitty.${R}"
  fi
}

pause() { printf '%s' "${D}press any key…${R}"; read -r -s -n 1 _; echo; }

# Parse keymaps.conf into tab-separated rows:
#   display \t lineno \t action \t rawkeys \t section
parse() {
  LC_ALL=C awk '
  function sym(t,   l) {
    l = tolower(t)
    if (l=="cmd"||l=="super"||l=="command") return "⌘"
    if (l=="shift") return "⇧"
    if (l=="alt"||l=="opt"||l=="option") return "⌥"
    if (l=="ctrl"||l=="control") return "⌃"
    if (l=="left") return "←";  if (l=="right") return "→"
    if (l=="up") return "↑";    if (l=="down") return "↓"
    if (l=="enter"||l=="return") return "↵"
    if (l=="backspace") return "⌫"; if (l=="delete") return "⌦"
    if (l=="tab") return "⇥"
    return ""
  }
  function word(t,   l) {
    l = tolower(t)
    if (l=="equal") return "="; if (l=="minus") return "-"
    if (l=="plus") return "+";  if (l=="slash") return "/"
    if (l=="backslash") return "\\"; if (l=="comma") return ","
    if (l=="period") return ".";  if (l=="grave") return "`"
    if (l=="semicolon") return ";"; if (l=="apostrophe") return "\047"
    if (l=="escape"||l=="esc") return "Esc"
    if (l=="space") return "Space"
    if (l=="page_up") return "PgUp"; if (l=="page_down") return "PgDn"
    if (l=="home") return "Home"; if (l=="end") return "End"
    if (l ~ /^f[0-9]+$/) return toupper(l)
    if (length(t)==1) return toupper(t)
    return t
  }
  # pretty-print keys; sets global W to the on-screen width
  function pretty(k,   seq, ns, s, parts, n, i, out, x) {
    out = ""; W = 0
    ns = split(k, seq, ">")
    for (s = 1; s <= ns; s++) {
      if (s > 1) { out = out " › "; W += 3 }
      n = split(seq[s], parts, "+")
      for (i = 1; i <= n; i++) {
        x = sym(parts[i])
        if (x != "") { out = out x; W += 1 }
        else { x = word(parts[i]); out = out x; W += length(x) }
      }
    }
    return out
  }
  function pad(n,   s) { s = ""; while (n-- > 0) s = s " "; return s }
  function dw(s,   t) { t = s; gsub(/[\200-\277]/, "", t); return length(t) }   # on-screen width
  function cut(s, n,   x) { if (dw(s) <= n) return s
    x = substr(s, 1, n - 1); while (dw(x) > n - 1) x = substr(x, 1, length(x) - 1)
    sub(/[\300-\377][\200-\277]*$/, "", x); return x "…" }

  BEGIN { sec = "General"; desc = "" }
  /^##[ \t]/ { sec = $0; sub(/^##[ \t]+/, "", sec); desc = ""; next }
  /^#:/      { desc = $0; sub(/^#:[ \t]*/, "", desc); next }
  /^[ \t]*map[ \t]/ {
    line = $0
    sub(/^[ \t]*map[ \t]+/, "", line)
    while (line ~ /^--/) {                      # skip map options
      if (line ~ /^--[^ \t]*=/) sub(/^[^ \t]+[ \t]+/, "", line)
      else { sub(/^[^ \t]+[ \t]+/, "", line); sub(/^[^ \t]+[ \t]+/, "", line) }
    }
    keys = line; sub(/[ \t].*$/, "", keys)
    act  = line; sub(/^[^ \t]+[ \t]*/, "", act)
    p = pretty(keys)
    d = (desc != "") ? desc : act
    d = cut(d, DW)
    disp = "  " Y p R pad(KW - W) "  " F d R pad(DW + 2 - dw(d)) D sec R
    printf "%s\t%d\t%s\t%s\t%s\t%s\n", disp, NR, act, keys, sec, "map " keys " " act
    desc = ""; next
  }
  /^[ \t]*$/ { desc = ""; next }
  ' Y="$Y" F="$F" D="$D" R="$R" KW="$KW" DW="$DW" "$KEYMAPS"
}

CHEATS="$DIR/cheats.txt"

# Parse cheats.txt into the same row format (lineno is "c<N>"):
#   display \t c<N> \t command-or-key \t key \t section \t preview
parse_cheats() {
  [ -f "$CHEATS" ] || return 0
  LC_ALL=C awk '
  function pad(n,   s) { s = ""; while (n-- > 0) s = s " "; return s }
  function dw(s,   t) { t = s; gsub(/[\200-\277]/, "", t); return length(t) }   # on-screen width
  function cut(s, n,   x) { if (dw(s) <= n) return s
    x = substr(s, 1, n - 1); while (dw(x) > n - 1) x = substr(x, 1, length(x) - 1)
    sub(/[\300-\377][\200-\277]*$/, "", x); return x "…" }
  BEGIN { sec = "Tools" }
  /^##[ \t]/ { sec = $0; sub(/^##[ \t]+/, "", sec); next }
  /^#/ || /^[ \t]*$/ { next }
  {
    line = $0; i = 0; pos = 0
    while ((i = index(substr(line, pos + 1), " | ")) > 0) pos += i
    if (pos == 0) next
    k = substr(line, 1, pos - 1); d = substr(line, pos + 3)
    cmd = (k ~ /^\$ /); if (cmd) k = substr(k, 3)
    shown = cut(k, KW)
    dd = cut(d, DW)
    col = cmd ? C : Y
    disp = "  " col shown R pad(KW - dw(shown)) "  " F dd R pad(DW + 2 - dw(dd)) D sec R
    prev = cmd ? "$ " k "   (enter copies it)" : k "  —  " d
    printf "%s\tc%d\t%s\t%s\t%s\t%s\n", disp, NR, (cmd ? k : ""), k, sec, prev
  }' Y="$Y" C="$C" F="$F" D="$D" R="$R" KW="$KW" DW="$DW" "$CHEATS"
}

all_rows() { parse; parse_cheats; }

sections() { awk '/^##[ \t]/ { s=$0; sub(/^##[ \t]+/,"",s); print s }' "$KEYMAPS"; }

# delete map at line N, plus the "#:" description just above it
delete_line() {
  local n="$1" tmp
  tmp="$(mktemp)"
  awk -v n="$n" '
    { L[NR] = $0 }
    END {
      skip = (n > 1 && L[n-1] ~ /^#:/) ? n-1 : n
      for (i = 1; i <= NR; i++) if (i < skip || i > n) print L[i]
    }' "$KEYMAPS" > "$tmp" && cat "$tmp" > "$KEYMAPS"
  rm -f "$tmp"
}

# insert "#: desc" + "map keys action" at the end of a section (created if missing)
insert_map() {
  local keys="$1" action="$2" desc="$3" sec="$4" tmp
  tmp="$(mktemp)"
  awk -v keys="$keys" -v act="$action" -v desc="$desc" -v sec="$sec" '
    { L[NR] = $0 }
    /^##[ \t]/ { s = $0; sub(/^##[ \t]+/, "", s); insec = (s == sec); if (insec) target = NR; next }
    insec && /^[ \t]*map[ \t]/ { target = NR }
    END {
      for (i = 1; i <= NR; i++) {
        print L[i]
        if (i == target) { print "#: " desc; print "map " keys " " act }
      }
      if (!target) { print ""; print "## " sec; print "#: " desc; print "map " keys " " act }
    }' "$KEYMAPS" > "$tmp" && cat "$tmp" > "$KEYMAPS"
  rm -f "$tmp"
}

# ── add flow ─────────────────────────────────────────────────
add_shortcut() {
  local keys action desc sec choice existing line
  clear
  echo "${B}${C}  ＋ Add a kitty shortcut${R}"
  echo
  echo "${F}  Key format:${R} modifiers joined with ${Y}+${R}   e.g. ${Y}cmd+shift+k${R}, ${Y}ctrl+alt+p${R}, ${Y}cmd+f1${R}"
  echo "${D}  modifiers: cmd  shift  alt  ctrl   ·   symbols: slash comma equal minus [ ]${R}"
  echo "${D}  Not sure of a key's name? Press ⌘⇧K in another tab to see it${R}"
  echo
  while :; do
    read -e -r -p "  Shortcut ❯ " keys
    keys="$(printf '%s' "$keys" | tr -d '[:space:]')"
    [ -z "$keys" ] && { echo "  ${D}cancelled${R}"; return 1; }
    case "$keys" in \#*) echo "  ${Y}That doesn't look like a key combo, try again.${R}"; continue ;; esac
    existing="$(parse | awk -F'\t' -v k="$keys" '$4 == k { print $2 "\t" $3; exit }')"
    if [ -n "$existing" ]; then
      line="${existing%%$'\t'*}"
      echo "  ${Y}⚠ $keys is already mapped to:${R} ${existing#*$'\t'}"
      read -r -p "  Replace it? [y/N] " choice
      case "$choice" in y|Y) delete_line "$line"; break ;; *) continue ;; esac
    fi
    break
  done

  echo
  echo "${F}  What should it do?${R} ${D}(any kitty action — https://sw.kovidgoyal.net/kitty/actions/)${R}"
  echo "${D}    launch --type=tab --tab-title=htop htop     open htop in a new tab"
  echo "    launch --location=vsplit --cwd=current       split right in the same folder"
  echo "    send_text all git status\\r                   type and run a command"
  echo "    goto_tab 3  ·  next_layout  ·  toggle_fullscreen  ·  kitten my_kitten.py${R}"
  read -e -r -p "  Action ❯ " action
  [ -z "$action" ] && { echo "  ${D}cancelled${R}"; return 1; }

  read -e -r -p "  Description (what shows in ⌘/) ❯ " desc
  [ -z "$desc" ] && desc="$action"

  echo
  echo "${F}  Section:${R}"
  local i=1 names=()
  while IFS= read -r s; do names+=("$s"); echo "    ${Y}$i${R}) $s"; i=$((i+1)); done < <(sections)
  read -e -r -p "  Pick a number or type a new section name ❯ " choice
  if [[ "$choice" =~ ^[0-9]+$ ]] && [ "$choice" -ge 1 ] && [ "$choice" -le "${#names[@]}" ]; then
    sec="${names[$((choice-1))]}"
  elif [ -n "$choice" ]; then
    sec="$choice"
  else
    sec="Custom"
  fi

  insert_map "$keys" "$action" "$desc" "$sec"
  echo
  echo "  ${G}✓ Added${R}  ${Y}$keys${R} → $action  ${D}[$sec]${R}"
  reload_kitty
}

edit_at() {
  local ed="${VISUAL:-${EDITOR:-}}"
  if [ -z "$ed" ]; then
    for e in nvim vim nano; do command -v "$e" >/dev/null 2>&1 && { ed="$e"; break; }; done
  fi
  case "$ed" in
    *code*|*cursor*|*zed*|*subl*) $ed --wait "$KEYMAPS" ;;   # GUI editors: no +LINE
    *) $ed +"$1" "$KEYMAPS" ;;
  esac
  reload_kitty
  sleep 0.6
}

# ── views ────────────────────────────────────────────────────
browse_fzf() {
  local out key row ln act header
  header="enter: edit shortcut / copy command · ctrl-a: add · ctrl-d: delete · ctrl-e: edit cheats · esc: close"
  while :; do
    out="$(all_rows | fzf --ansi --no-sort --layout=reverse --border \
            --delimiter=$'\t' --with-nth=1 \
            --prompt='  ⌨  ' --header="$header" \
            --preview='printf "%s" {6}' --preview-window='down:2:wrap' \
            --color='fg:#ada37a,bg:#181c27,hl:#cc8a3e,fg+:#f3f3f3,bg+:#2b3040,hl+:#dcde7b' \
            --color='info:#555555,prompt:#2f97c6,pointer:#d33060,header:#8a8466,border:#2b3040,preview-fg:#8a8466' \
            --expect=ctrl-a,ctrl-d,ctrl-e,enter)" || return 0
    key="$(printf '%s\n' "$out" | sed -n 1p)"
    row="$(printf '%s\n' "$out" | sed -n 2p)"
    ln="$(printf '%s' "$row" | cut -f2)"
    cmd="$(printf '%s' "$row" | cut -f3)"
    act="$(printf '%s' "$row" | cut -f4)"  # raw keys
    case "$key" in
      ctrl-a) add_shortcut; pause ;;
      ctrl-e) KEYMAPS_SAVE="$KEYMAPS"; KEYMAPS="$CHEATS"
              edit_at "${ln#c}"; KEYMAPS="$KEYMAPS_SAVE" ;;
      ctrl-d)
        [ -z "$ln" ] && continue
        case "$ln" in c*) echo "  ${Y}That's a cheat-sheet entry — use ctrl-e to edit cheats.txt.${R}"; sleep 1.2; continue ;; esac
        read -r -p "  Delete ${act}? [y/N] " c
        case "$c" in y|Y) delete_line "$ln"; reload_kitty; sleep 0.6 ;; esac ;;
      enter|"")
        case "$ln" in
          "") ;;
          c*) if [ -n "$cmd" ]; then printf '%s' "$cmd" | pbcopy && echo "  ${G}✓ Copied:${R} $cmd"; sleep 0.9; fi ;;
          *)  edit_at "$ln" ;;
        esac ;;
    esac
  done
}

browse_plain() {
  local last="" c
  while :; do
    clear
    echo "${B}${C}  kitty shortcuts${R}   ${D}(install fzf for search: brew install fzf)${R}"
    all_rows | while IFS=$'\t' read -r disp ln act keys sec _; do
      if [ "$sec" != "$last" ]; then echo; echo "  ${B}${G}$sec${R}"; last="$sec"; fi
      printf '%s\n' "${disp%  *}"
    done
    echo
    read -r -s -n 1 -p "  ${Y}a${R} add · ${Y}e${R} edit file · ${Y}q${R} quit " c; echo
    case "$c" in
      a) add_shortcut; pause ;;
      e) edit_at 1 ;;
      *) return 0 ;;
    esac
  done
}

# ── main ─────────────────────────────────────────────────────
[ -f "$KEYMAPS" ] || { echo "No keymaps file at $KEYMAPS"; pause; exit 1; }
case "${1:-}" in
  add)  add_shortcut; pause ;;
  list) all_rows | cut -f1 ;;
  showkey)
    k="$(find_kitten)"
    [ -z "$k" ] && { echo "Couldn't find the kitten binary."; pause; exit 1; }
    clear
    echo "${B}${C}  Press any key combo to see its kitty name.${R}  ${D}Ctrl+C to close.${R}"
    echo "${D}  (Combos already mapped in kitty run their shortcut instead of showing here.)${R}"
    echo
    "$k" show_key -m kitty ;;
  *)    if command -v fzf >/dev/null 2>&1; then browse_fzf; else browse_plain; fi ;;
esac
