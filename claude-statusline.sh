#!/usr/bin/env bash
# Claude Code status line: model · context bar + % · session $ · 5h limit · git branch
# Wired up in ~/.claude/settings.json → "statusLine".
in="$(cat)"
IFS=$'\t' read -r model pct cost five dir < <(jq -r '[
  (.model.display_name // "Claude"),
  ((.context_window.used_percentage // 0) | floor),
  (.cost.total_cost_usd // 0),
  ((.rate_limits.five_hour.used_percentage // -1) | floor),
  (.workspace.current_dir // .cwd // "")
] | @tsv' <<<"$in")

E=$'\033'; R="$E[0m"; DIM="$E[38;2;138;132;102m"
GRN="$E[38;2;166;166;93m"; ORG="$E[38;2;204;138;62m"; RED="$E[38;2;211;48;96m"; BLU="$E[38;2;47;151;198m"
color() { if [ "$1" -ge 80 ]; then printf '%s' "$RED"; elif [ "$1" -ge 50 ]; then printf '%s' "$ORG"; else printf '%s' "$GRN"; fi; }

filled=$(( pct / 10 )); bar=""
for i in 0 1 2 3 4 5 6 7 8 9; do [ "$i" -lt "$filled" ] && bar+="█" || bar+="░"; done

out="${BLU}${model}${R}  $(color "$pct")${bar} ${pct}%${R} ${DIM}ctx${R}"
out+="  ${DIM}\$$(printf '%.2f' "$cost")${R}"
[ "$five" -ge 0 ] 2>/dev/null && out+="  $(color "$five")5h ${five}%${R}"
branch="$(git -C "${dir:-.}" branch --show-current 2>/dev/null)"
[ -n "$branch" ] && out+="  ${DIM}⎇ ${branch}${R}"
printf '%s\n' "$out"
