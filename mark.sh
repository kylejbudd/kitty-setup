#!/usr/bin/env bash
# mark.sh — ⌘⌥M: add a highlighted word to the pane you were in (words stack up).
#   mark.sh <window-id>          ask for a word + color, add it
#   mark.sh clear <window-id>    forget this pane's words (used by ⌃⌘M)
# kitty allows one highlight set per pane with 3 colors, so this keeps the
# pane's word list in a temp file and re-applies all of them each time.
K="$(command -v kitten || echo /Applications/kitty.app/Contents/MacOS/kitten)"
if [ "$1" = clear ]; then rm -f "${TMPDIR:-/tmp}/kitty-marks-$2"; exit 0; fi
WIN="$1"; LIST="${TMPDIR:-/tmp}/kitty-marks-$WIN"

B=$'\033[38;2;47;151;198m'; D=$'\033[38;2;110;110;110m'; R=$'\033[0m'
RED=$'\033[48;2;171;56;52m\033[38;2;243;243;243m'; ORG=$'\033[48;2;204;138;62m\033[38;2;24;28;39m'; BLU=$'\033[48;2;47;151;198m\033[38;2;24;28;39m'

echo; echo "  ${B}Highlight what?${R} ${D}(case-insensitive · Enter to cancel)${R}"
if [ -s "$LIST" ]; then
  printf '  %salready highlighted:%s' "$D" "$R"
  while read -r c w; do case $c in 1) printf ' %s %s %s' "$RED" "$w" "$R";; 2) printf ' %s %s %s' "$ORG" "$w" "$R";; *) printf ' %s %s %s' "$BLU" "$w" "$R";; esac; done < "$LIST"; echo
fi
read -e -r -p "  word ❯ " word
[ -z "$word" ] && exit 0
printf '  color: %s 1 red %s  %s 2 orange %s  %s 3 blue %s  %s(Enter = blue)%s ❯ ' "$RED" "$R" "$ORG" "$R" "$BLU" "$R" "$D" "$R"
read -r -n 1 color; echo
case "$color" in 1|2|3) ;; *) color=3 ;; esac

echo "$color $word" >> "$LIST"
spec=(); while read -r c w; do spec+=("$c" "$w"); done < "$LIST"
"$K" @ create-marker --match "id:$WIN" itext "${spec[@]}" 2>/dev/null \
  || { echo "  Couldn't add the highlight."; read -r -s -n 1; }
