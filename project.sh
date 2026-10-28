#!/usr/bin/env bash
# project.sh — pick a project under ~/Projects and open it in a new named tab.
# Bound to ⌘⇧O in keymaps.conf. Lists:
#   ● git repos (any depth up to 4, including worktrees/submodules)
#   ○ plain folders at the top level that aren't git repos (local projects)
# Uses fzf if installed, else a numbered menu.

ROOT="${PROJECTS_DIR:-$HOME/Projects}"

find_kitten() {
  if command -v kitten >/dev/null 2>&1; then echo kitten; return; fi
  for p in /Applications/kitty.app/Contents/MacOS/kitten \
           "$HOME/Applications/kitty.app/Contents/MacOS/kitten"; do
    [ -x "$p" ] && { echo "$p"; return; }
  done
}

G=$'\033[38;2;166;166;93m'; D=$'\033[38;2;120;120;120m'; R=$'\033[0m'

# rows: display \t relative-path \t kind
list() {
  local repos d rel
  repos="$(find "$ROOT" -maxdepth 4 -name .git -prune 2>/dev/null | sed 's#/\.git$##' | sort)"
  # git repos
  printf '%s\n' "$repos" | while IFS= read -r d; do
    [ -z "$d" ] && continue
    rel="${d#$ROOT/}"
    printf '%s● %s%s\t%s\tgit\n' "$G" "$rel" "$R" "$rel"
  done
  # top-level folders that aren't repos and don't contain any
  for d in "$ROOT"/*/; do
    d="${d%/}"; [ -d "$d" ] || continue
    printf '%s\n' "$repos" | grep -Fxq "$d" && continue
    printf '%s\n' "$repos" | grep -Fq "$d/" && continue
    rel="${d#$ROOT/}"
    printf '%s○ %s  %slocal%s\t%s\tlocal\n' "$D" "$rel" "$D" "$R" "$rel"
  done
}

[ -d "$ROOT" ] || { echo "No $ROOT folder"; read -r -s -n 1; exit 1; }

if command -v fzf >/dev/null 2>&1; then
  pick="$(list | fzf --ansi --layout=reverse --border --prompt='  📁 ' \
          --delimiter=$'\t' --with-nth=1 \
          --header='enter: open in new tab · esc: cancel   (● git repo · ○ local folder)' \
          --preview="cd '$ROOT'/{2} 2>/dev/null && { git log --oneline -8 --color=always 2>/dev/null || ls -la; }" \
          --preview-window='down:9' \
          --color='fg:#ada37a,bg:#181c27,hl:#cc8a3e,fg+:#f3f3f3,bg+:#2b3040,hl+:#dcde7b' \
          --color='info:#555555,prompt:#2f97c6,pointer:#d33060,header:#8a8466,border:#2b3040' \
        | cut -f2)"
else
  repos=(); while IFS=$'\t' read -r _ r _; do repos+=("$r"); done < <(list)
  i=1; for r in "${repos[@]}"; do printf '  %2d) %s\n' "$i" "$r"; i=$((i+1)); done
  read -r -p "  Open which? " n
  [[ "$n" =~ ^[0-9]+$ ]] && pick="${repos[$((n-1))]}"
fi

[ -z "${pick:-}" ] && exit 0
k="$(find_kitten)"
[ -z "$k" ] && { echo "Couldn't find the kitten binary."; read -r -s -n 1; exit 1; }
"$k" @ launch --type=tab --cwd="$ROOT/$pick" --tab-title="$(basename "$pick")" >/dev/null
