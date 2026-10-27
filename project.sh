#!/usr/bin/env bash
# project.sh — pick a repo under ~/Projects and open it in a new named tab.
# Bound to ⌘⇧O in keymaps.conf. Uses fzf if installed, else a numbered menu.

ROOT="${PROJECTS_DIR:-$HOME/Projects}"

find_kitten() {
  if command -v kitten >/dev/null 2>&1; then echo kitten; return; fi
  for p in /Applications/kitty.app/Contents/MacOS/kitten \
           "$HOME/Applications/kitty.app/Contents/MacOS/kitten"; do
    [ -x "$p" ] && { echo "$p"; return; }
  done
}

# git repos up to 4 levels deep, shown relative to ~/Projects
list() {
  find "$ROOT" -maxdepth 4 -type d -name .git -prune 2>/dev/null \
    | sed -e 's#/\.git$##' -e "s#^$ROOT/##" | sort
}

[ -d "$ROOT" ] || { echo "No $ROOT folder"; read -r -s -n 1; exit 1; }

if command -v fzf >/dev/null 2>&1; then
  pick="$(list | fzf --layout=reverse --border --prompt='  📁 ' \
          --header='enter: open in new tab · esc: cancel' \
          --preview="git -C '$ROOT'/{} log --oneline -8 --color=always 2>/dev/null" \
          --preview-window='down:9' \
          --color='fg:#ada37a,bg:#181c27,hl:#cc8a3e,fg+:#f3f3f3,bg+:#2b3040,hl+:#dcde7b' \
          --color='info:#555555,prompt:#2f97c6,pointer:#d33060,header:#8a8466,border:#2b3040')"
else
  repos=(); while IFS= read -r r; do repos+=("$r"); done < <(list)
  i=1; for r in "${repos[@]}"; do printf '  %2d) %s\n' "$i" "$r"; i=$((i+1)); done
  read -r -p "  Open which? " n
  [[ "$n" =~ ^[0-9]+$ ]] && pick="${repos[$((n-1))]}"
fi

[ -z "${pick:-}" ] && exit 0
k="$(find_kitten)"
[ -z "$k" ] && { echo "Couldn't find the kitten binary."; read -r -s -n 1; exit 1; }
"$k" @ launch --type=tab --cwd="$ROOT/$pick" --tab-title="$(basename "$pick")" >/dev/null
