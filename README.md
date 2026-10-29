# kitty home setup

kitty with the Ciapre theme, slanted folder tabs with a status bar, a searchable shortcut + tool cheat sheet, and lazygit, yazi, delta, zoxide, atuin, ripgrep, fzf and friends — wired together. Work-only pieces (AWS login, bastion tunnels, work startup tabs) are left out.

## Install (macOS)

```bash
git clone https://github.com/Mr-Takagi/kitty-home-setup.git
cd kitty-home-setup
bash install.sh                     # asks before each step
# or: bash install.sh --yes         # accept all defaults
```

It installs Homebrew (if missing), kitty, the RobotoMono Nerd Font and the tools, copies the configs, sets up git and `~/.zshrc`, then runs `test.sh`. Anything it replaces is backed up next to the original as `*.backup-<date>`.

After it finishes:

1. Quit kitty (⌘Q) and reopen it.
2. Press **⌘/** — every shortcut and tool tip, searchable.
3. Optional: set a global hotkey for the drop-down terminal in **System Settings → Keyboard → Keyboard Shortcuts → Services → General → "Quick access to kitty"**.
4. Allow kitty's notifications when macOS asks.
5. Restart Claude Code to see the new status line (`/context` shows the full breakdown).

## Test

```bash
bash test.sh
```

Checks apps, font, tools, config files, scripts, git and zsh setup, runs a few live checks, then prints a checklist of things to try inside kitty.

## What's included

The installer copies each file in this repo to where it belongs:

| Where | What |
|---|---|
| `~/.config/kitty/kitty.conf` | Font, splits layout, tab bar, notifications |
| `~/.config/kitty/keymaps.conf` | All shortcuts (what ⌘/ reads; add more with ⌘⌥/) |
| `~/.config/kitty/ciapre.conf` | Colors |
| `~/.config/kitty/marks.conf` | Highlight colors (kept separate so ⌘⇧T doesn't touch them) |
| `~/.config/kitty/themes/` | 10 extra themes for ⌘⇧T (listed under **User**): Nordic, Aura, Oldworld, Embark, Bamboo, Melange Dark, Cyberdream, Cyberdream Muted, Lackluster, Tokyodark |
| `~/.config/kitty/tab_bar.py` | Folder tabs + status (kube context, clock) |
| `~/.config/kitty/keys.sh` · `cheats.txt` | ⌘/ help page and its tool cheat sheet |
| `~/.config/kitty/diffpick.sh` | ⌘⌥Y changed-files picker |
| `~/.config/kitty/project.sh` | ⌘⇧O repo picker |
| `~/.config/kitty/mark.sh` | ⌘⌥M highlight words |
| `~/.config/kitty/open-actions.conf` | Clicked file links open in nvim |
| `~/.config/kitty/quick-access-terminal.conf` | Drop-down terminal |
| `~/.config/kitty/claude-statusline.sh` | Claude Code status line: model · context % bar · session $ · 5h limit · git branch |
| `~/.config/yazi/yazi.toml` (from `yazi.toml`) | Show hidden files |
| `~/Library/Application Support/lazygit/config.yml` (from `lazygit.yml`) | delta diffs, icons, theme |
| `~/.zshrc` (kitty-tools block) | zoxide, atuin, `y`, `lg`, `rgk`, eza/bat aliases |
| `~/.gitconfig` | delta pager, kitty difftool |
| `~/.claude/settings.json` | `statusLine` → the script above (optional step) |

## Key shortcuts

| Key | Does |
|---|---|
| ⌘/ · ⌘⌥/ · ⌘⇧K | Help · add shortcut · show a key's name |
| ⌘↵ · ⌘⇧↵ · ⌘ + arrows · ⌘Z | Split right · split down · move between panes · zoom pane |
| ⌘P · ⌘⇧O · ⌘1–9 | Tab picker · open a repo · jump to tab |
| ⌘G · ⌘Y | lazygit · yazi |
| ⌘⌥Y · ⌘⇧Y | Changed-files picker · all changes side-by-side |
| ⌘⇧M · ⌘⌥M · ⌃⌘M | Highlight errors/warnings · your own word · clear |
| ⌘⇧U · ⌘⇧C · ⌘⇧H | Pick a URL · copy a path · copy a git hash |
| ⌃⌘↑↓ · ⌘⇧X · ⌘⌥L · ⌘⌥A | Jump prompts · last output · copy last output · copy everything |
| ⌘⇧Space | Drop-down terminal (kitty 0.42+) |
| ⌘, · ⌘⇧R | Edit config · reload |

## Undo

Restore any `*.backup-<date>` copy the installer made, and delete the `# >>> kitty-tools >>>` block from `~/.zshrc`.

## Update later

```bash
cd kitty-home-setup && git pull && bash install.sh
```
