#!/usr/bin/env bash
# diffpick.sh — ⌘⌥Y: list your uncommitted changes with git info, preview each,
# open one side-by-side in kitty diff, then come back to the list.
#   enter   side-by-side diff of that file (q in the diff returns here)
#   ctrl-s  stage / unstage that file
#   esc     close
cd "${1:-.}" || exit 1
if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "  Not inside a git repo."; read -r -s -n 1; exit 0
fi
command -v fzf >/dev/null || { echo "  Needs fzf (brew install fzf)."; read -r -s -n 1; exit 0; }
COLS="$(stty size 2>/dev/null </dev/tty | awk '{print $2}')"; [ -z "$COLS" ] && COLS=160
LW=$(( COLS * 55 / 100 - 6 ))
KITTEN="$(command -v kitten || echo /Applications/kitty.app/Contents/MacOS/kitten)"

E=$'\033'; R="$E[0m"; B="$E[1m"
Y="$E[38;2;204;138;62m"; G="$E[38;2;166;166;93m"; C="$E[38;2;47;151;198m"
RED="$E[38;2;211;48;96m"; F="$E[38;2;173;163;122m"; D="$E[38;2;120;120;120m"

# Rows: display \t X \t Y \t path
rows() {
  git -c core.quotepath=off status --porcelain=v1 --untracked-files=all | while IFS= read -r line; do
    x="${line:0:1}"; y="${line:1:1}"; path="${line:3}"
    case "$path" in *" -> "*) path="${path##* -> }" ;; esac
    path="${path%\"}"; path="${path#\"}"
    if [ "$x$y" = "??" ]; then icon="${C}+${R}"; state="${C}untracked${R}"; kind="new"
    else
      if   [ "$x" != " " ] && [ "$y" != " " ]; then icon="${Y}◐${R}"; state="${Y}partly   ${R}"
      elif [ "$x" != " " ];                    then icon="${G}●${R}"; state="${G}staged   ${R}"
      else                                          icon="${D}○${R}"; state="${D}unstaged ${R}"; fi
      k="$x"; [ "$k" = " " ] && k="$y"
      case "$k" in M) kind="modified";; A) kind="added";; D) kind="deleted";; R) kind="renamed";; C) kind="copied";; U) kind="conflict";; *) kind="$k";; esac
    fi
    printf '%s %s  %s%-9s%s %s\t%s\t%s\t%s\n' "$icon" "$state" "$F" "$kind" "$R" "$path" "$x" "$y" "$path"
  done
}

header() {
  local branch up ab ahead behind sync last n_st n_un n_new
  branch="$(git symbolic-ref --short -q HEAD || echo "detached @ $(git rev-parse --short HEAD)")"
  up="$(git rev-parse --abbrev-ref --symbolic-full-name '@{u}' 2>/dev/null)"
  if [ -n "$up" ]; then
    ab="$(git rev-list --left-right --count "$up"...HEAD 2>/dev/null)"
    behind="${ab%%[[:space:]]*}"; ahead="${ab##*[[:space:]]}"
    sync="${G}↑$ahead ahead${R}  ${RED}↓$behind behind${R}  ${D}$up${R}"
  else
    sync="${D}not pushed yet (no upstream)${R}"
  fi
  last="$(git log -1 --format='%h %s · %cr' 2>/dev/null | cut -c1-200)"
  st="$(git status --porcelain=v1 --untracked-files=all)"
  n_st=$(printf '%s\n' "$st" | grep -c '^[MADRCU]')
  n_un=$(printf '%s\n' "$st" | grep -c '^.[MADRCU]')
  n_new=$(printf '%s\n' "$st" | grep -c '^??')
  # wrap long pieces to the list's width so nothing gets cut off
  wrapc() { printf '%s\n' "$2" | fold -s -w "$LW" | while IFS= read -r l; do printf '%s%s%s\n' "$1" "$l" "$R"; done; }
  wrapc "$B$Y" "⎇ $branch"
  if [ -n "$up" ]; then
    printf '%s\n' "${G}↑$ahead ahead${R}  ${RED}↓$behind behind${R}"
    wrapc "$D" "tracking $up"
  else
    wrapc "$D" "not pushed yet (no upstream)"
  fi
  wrapc "$F" "last: $last"
  printf '%s\n' "${G}● $n_st staged${R}  ${D}○ $n_un unstaged${R}  ${C}+ $n_new new${R}  ${Y}◐${R}${D}=partly${R}"
  wrapc "$D" "enter: diff · ctrl-s: stage/unstage file · ctrl-a: stage parts · ctrl-r: unstage parts · ctrl-/: bigger preview · shift-↑↓: scroll preview · esc: close"
}

PREVIEW='p={4}; xy={2}{3}
w=${FZF_PREVIEW_COLUMNS:-80}
show() { if command -v delta >/dev/null; then delta --width="$w"; else cat; fi; }
if [ "$xy" = "??" ]; then git -c core.pager=cat diff --no-index --color=always -- /dev/null "$p" | show
else git -c core.pager=cat diff HEAD --color=always -- "$p" | show; fi'

last=""
while :; do
  list="$(rows)"
  if [ -z "$list" ]; then echo "  No uncommitted changes."; read -r -s -n 1; exit 0; fi
  out="$(printf '%s\n' "$list" | fzf --ansi --layout=reverse --border \
      --delimiter=$'\t' --with-nth=1 --prompt='  changed ❯ ' \
      --header="$(header)" \
      --preview="$PREVIEW" --preview-window='right:45%:wrap' \
      --bind 'ctrl-/:change-preview-window(down,75%,wrap|right,45%,wrap)' \
      --expect=ctrl-s,ctrl-a,ctrl-r,enter \
      --color='fg:#ada37a,bg:#181c27,hl:#cc8a3e,fg+:#f3f3f3,bg+:#2b3040,hl+:#dcde7b' \
      --color='info:#555555,prompt:#2f97c6,pointer:#d33060,header:#8a8466,border:#2b3040')" || exit 0
  key="$(printf '%s\n' "$out" | sed -n 1p)"
  row="$(printf '%s\n' "$out" | sed -n 2p)"
  [ -z "$row" ] && continue
  x="$(printf '%s' "$row" | cut -f2)"; y="$(printf '%s' "$row" | cut -f3)"; f="$(printf '%s' "$row" | cut -f4)"
  case "$key" in
    ctrl-a|ctrl-r)
      clear
      if [ "$key" = ctrl-a ]; then
        echo "${B}${G}Stage parts of $f${R}"
        [ "$x$y" = "??" ] && git add -N -- "$f"      # new file: let git split it into chunks
        cmd=(git add -p -- "$f")
      else
        echo "${B}${Y}Unstage parts of $f${R}"
        cmd=(git reset -p -q -- "$f")
      fi
      echo "${D}For each chunk:  y = yes   n = no   s = split into smaller chunks   e = edit lines by hand"
      echo "                 a = yes to all rest   d = no to all rest   q = done   ? = help${R}"
      echo
      "${cmd[@]}"
      ;;
    ctrl-s)
      if [ "$x$y" != "??" ] && [ "$x" != " " ]; then git restore --staged -- "$f"
      else git add -- "$f"; fi ;;
    *)
      if [ "$x$y" = "??" ]; then "$KITTEN" diff /dev/null "$f"
      else git difftool HEAD -- "$f"; fi ;;
  esac
  last="$f"
done
