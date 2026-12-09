# tab_bar.py — kitty custom tab bar: your slanted "folder" tabs, plus a status
# area on the right:   ⎈ kube-context   AWS 3h12m   ● 2 tunnels   14:32
#
# Enabled by `tab_bar_style custom` in kitty.conf. Refreshes every 15 seconds.
# Everything is read from local files (no commands run), and any error just
# hides that piece of the status instead of breaking the tab bar.

import glob
import json
import os
import re
import time
from datetime import datetime, timezone

from kitty.boss import get_boss
from kitty.fast_data_types import Screen, add_timer
from kitty.tab_bar import (
    DrawData,
    ExtraData,
    TabBarData,
    as_rgb,
    draw_tab_with_slant,
)

# Colors come from the active theme's palette (color0–15), so the status
# area follows whatever theme you pick with ⌘⇧T. Hex values are fallbacks.
from kitty.fast_data_types import get_options

PALETTE = {"dim": (8, 0x8A8466), "green": (10, 0xA6A65D), "yellow": (3, 0xCC8A3E),
           "red": (9, 0xD33060), "blue": (12, 0x2F97C6)}


def pal(name):
    idx, fallback = PALETTE[name]
    try:
        c = getattr(get_options(), f"color{idx}")
        return (c.red << 16) | (c.green << 8) | c.blue
    except Exception:
        return fallback


HOME = os.path.expanduser("~")
REFRESH_SECONDS = 15.0

_timer = None
_tunnels: list = []
_cache: dict = {}


def _redraw(_timer_id=None):
    for tm in get_boss().all_tab_managers:
        tm.mark_tab_bar_dirty()


def _cached(key, path, loader):
    """Re-run loader only when the file's mtime changes."""
    try:
        mtime = os.path.getmtime(path)
    except OSError:
        return None
    hit = _cache.get(key)
    if hit and hit[0] == mtime:
        return hit[1]
    try:
        val = loader(path)
    except Exception:
        val = None
    _cache[key] = (mtime, val)
    return val


# ── kube context ─────────────────────────────────────────────
def _read_kube_context(path):
    with open(path) as f:
        for line in f:
            if line.startswith("current-context:"):
                ctx = line.split(":", 1)[1].strip().strip("'\"")
                # EKS ARNs → just the cluster name
                return ctx.rsplit("/", 1)[-1] if ctx.startswith("arn:") else ctx
    return None


def kube_context():
    path = os.environ.get("KUBECONFIG", "").split(":")[0] or os.path.join(HOME, ".kube", "config")
    return _cached("kube", path, _read_kube_context)


# ── AWS session time left ────────────────────────────────────
def _parse_ts(s):
    s = str(s).strip().replace("UTC", "+00:00").replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.timestamp()


def _sso_expiry():
    best = None
    for p in glob.glob(os.path.join(HOME, ".aws", "sso", "cache", "*.json")):
        def load(path):
            with open(path) as f:
                d = json.load(f)
            return _parse_ts(d["expiresAt"]) if "accessToken" in d and "expiresAt" in d else None
        exp = _cached("sso:" + p, p, load)
        if exp and (best is None or exp > best):
            best = exp
    return best


def _credentials_expiry(path):
    best = None
    with open(path) as f:
        for line in f:
            m = re.match(r"\s*(expiration|x_security_token_expires|aws_expiration|aws_session_expiration)\s*=\s*(\S+)", line)
            if m:
                exp = _parse_ts(m.group(2))
                if exp and (best is None or exp > best):
                    best = exp
    return best


def aws_status():
    exps = [e for e in (
        _sso_expiry(),
        _cached("creds", os.path.join(HOME, ".aws", "credentials"), _credentials_expiry),
    ) if e]
    if exps:
        left = max(exps) - time.time()
        if left <= 0:
            return "AWS expired", pal("red")
        h, m = int(left // 3600), int(left % 3600 // 60)
        return f"AWS {h}h{m:02d}m" if h else f"AWS {m}m", (pal("yellow") if left < 1800 else pal("green"))
    # fallback: the flag your startup session's AWS login writes
    try:
        t = os.path.getmtime("/tmp/aws_login_done")
        return "AWS ✓ " + time.strftime("%H:%M", time.localtime(t)), pal("green")
    except OSError:
        return None


# ── drawing ──────────────────────────────────────────────────
def _status_cells():
    cells = []
    ctx = kube_context()
    if ctx:
        cells.append((f"⎈ {ctx}", pal("red") if "prod" in ctx.lower() else pal("blue")))
    aws = aws_status()
    if aws:
        cells.append(aws)
    if _tunnels:
        label = _tunnels[0] if len(_tunnels) == 1 else f"{len(_tunnels)} tunnels"
        cells.append((f"● {label}", pal("green")))
    cells.append((time.strftime("%H:%M"), pal("dim")))
    return cells


def _draw_right_status(screen: Screen):
    try:
        cells = _status_cells()
    except Exception:
        return
    sep = "  "
    text_len = sum(len(t) for t, _ in cells) + len(sep) * len(cells) + 1
    room = screen.columns - screen.cursor.x
    while cells and text_len > room:          # drop leftmost items if tabs need the space
        t, _ = cells.pop(0)
        text_len -= len(t) + len(sep)
    if not cells:
        return
    screen.cursor.x = screen.columns - text_len
    screen.cursor.bg = 0                       # tab_bar_background
    screen.cursor.bold = screen.cursor.italic = False
    for t, color in cells:
        screen.cursor.fg = as_rgb(color)
        screen.draw(sep + t)
    screen.draw(" ")


def draw_tab(
    draw_data: DrawData,
    screen: Screen,
    tab: TabBarData,
    before: int,
    max_title_length: int,
    index: int,
    is_last: bool,
    extra_data: ExtraData,
) -> int:
    global _timer
    if _timer is None:
        _timer = add_timer(_redraw, REFRESH_SECONDS, True)

    # bastion tabs are titled "● name" while their tunnel is up (see bastion.zsh)
    if index == 1:
        _tunnels.clear()
    if tab.title.startswith("● "):
        _tunnels.append(tab.title[2:])

    end = draw_tab_with_slant(draw_data, screen, tab, before, max_title_length, index, is_last, extra_data)
    if is_last:
        _draw_right_status(screen)
    return end
