#!/usr/bin/env python3
"""
kitty_common.py — shared helpers for the kitty scripts in this folder.
(Python port of the pieces every aws-browse.sh / ws.sh / project.sh / etc.
script used to duplicate: colors, the fzf wrapper, kitten remote-control,
and the profile/region cache under ~/.cache/kitty-aws.)
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HOME = Path.home()

# ── Ciapre-ish ANSI colors (same codes the bash scripts used) ──────────
E = "\033"
R = E + "[0m"
B = E + "[1m"
Y = E + "[33m"
G = E + "[92m"
C = E + "[94m"
RED = E + "[91m"
F = E + "[39m"
D = E + "[90m"
INV = E + "[7m"
U = E + "[4m"
FZF_COLORS = "fg:-1,bg:-1,hl:3,fg+:15,bg+:8,hl+:11,info:8,prompt:12,pointer:9,header:8,border:8"


def say(*parts):
    print(*parts)


def pause(prompt="press any key…"):
    print(f"  {D}{prompt}{R}", end="", flush=True)
    try:
        import tty, termios
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            sys.stdin.read(1)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)
    except Exception:
        input()
    print()


def read_one_key(prompt=""):
    """Read a single keypress (no Enter needed); returns it as a string."""
    if prompt:
        print(prompt, end="", flush=True)
    try:
        import tty, termios
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            ch = sys.stdin.read(1)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)
        print()
        return ch
    except Exception:
        return input()[:1]


def find_kitten() -> str:
    k = shutil.which("kitten")
    if k:
        return k
    for p in ("/Applications/kitty.app/Contents/MacOS/kitten",
              str(HOME / "Applications/kitty.app/Contents/MacOS/kitten")):
        if os.path.exists(p):
            return p
    return "kitten"


def kitten_remote(args, **kw):
    """Run `kitten @ <args…>`, return (returncode, stdout)."""
    cp = subprocess.run([find_kitten(), "@", *args], capture_output=True, text=True, **kw)
    return cp.returncode, cp.stdout.strip()


def copy_to_clipboard(text: str):
    subprocess.run(["pbcopy"], input=text, text=True)


def copied(text: str):
    copy_to_clipboard(text)
    print(f"  {G}✓ Copied{R} {text}")
    import time
    time.sleep(0.7)


def open_url(url: str):
    subprocess.run(["open", url])


# ── fzf wrapper ──────────────────────────────────────────────
def run_fzf(rows, prompt="  ❯ ", header="", preview=None, preview_window=None,
            expect=None, delimiter="\t", with_nth="1", no_sort=True, extra=None):
    """
    rows: list[str] of already tab-delimited, display-colored lines.
    Returns (returncode, key, row):
      returncode 0   — a row was chosen (key is "" unless --expect matched a non-enter key)
      returncode 1   — a key in --expect was pressed with nothing to select (empty list)
      returncode 130 — esc / ctrl-c
    Mirrors the `out="$(... | fzf --expect=... )"; key=$(sed -n1p); row=$(sed -n2p)`
    pattern the original bash scripts used.
    """
    cmd = ["fzf", "--layout=reverse", "--border", "--ansi"]
    if no_sort:
        cmd.append("--no-sort")
    cmd += [f"--delimiter={delimiter}", f"--with-nth={with_nth}", f"--prompt={prompt}"]
    if header:
        cmd += [f"--header={header}"]
    if preview:
        cmd += [f"--preview={preview}"]
    if preview_window:
        cmd += [f"--preview-window={preview_window}"]
    if expect:
        cmd += [f"--expect={','.join(expect)}"]
    cmd += [f"--color={FZF_COLORS}"]
    if extra:
        cmd += extra
    proc = subprocess.run(cmd, input="\n".join(rows), text=True, capture_output=True)
    out = proc.stdout.split("\n")
    key = out[0] if expect else ""
    row = out[1] if len(out) > 1 else ""
    return proc.returncode, key, row


def fzf_available() -> bool:
    return shutil.which("fzf") is not None


def need(*tools):
    missing = [t for t in tools if shutil.which(t) is None]
    if missing:
        print(f"  Needs {' and '.join(missing)} (brew install {' '.join(missing)}).")
        pause()
        sys.exit(1)


# ── AWS profile / region cache (~/.cache/kitty-aws) ─────────────────
AWS_STATE = HOME / ".cache" / "kitty-aws"


def ensure_state() -> Path:
    AWS_STATE.mkdir(parents=True, exist_ok=True)
    return AWS_STATE


def aws_profiles():
    cp = subprocess.run(["aws", "configure", "list-profiles"], capture_output=True, text=True)
    return sorted(p for p in cp.stdout.splitlines() if p.strip())


def aws_region_for(profile: str) -> str:
    cp = subprocess.run(["aws", "configure", "get", "region", "--profile", profile],
                         capture_output=True, text=True)
    return cp.stdout.strip()


def load_settings(profile_file: Path, default_profile_hint: str = "cake_dev", shared_file: Path | None = None):
    """
    Load (profile, region) for a picker with its OWN remembered profile file
    (e.g. ecr-profile, ca-profile). Falls back to default_profile_hint if present
    among configured profiles, else to the shared EC2/ECS profile file, else cake_dev.
    """
    state = ensure_state()
    profile = profile_file.read_text().strip() if profile_file.exists() else ""
    if not profile:
        profiles = aws_profiles()
        if default_profile_hint in profiles:
            profile = default_profile_hint
        elif shared_file and shared_file.exists():
            profile = shared_file.read_text().strip() or os.environ.get("AWS_PROFILE", "cake_dev")
        else:
            profile = os.environ.get("AWS_PROFILE", "cake_dev")
        profile_file.write_text(profile)
    region_file = state / f"region.{profile}"
    region = region_file.read_text().strip() if region_file.exists() else ""
    if not region:
        region = aws_region_for(profile)
    region = region or "us-east-1"
    return profile, region


def pick_profile(profile_file: Path, current: str):
    need("fzf")
    profiles = aws_profiles()
    out = subprocess.run(["fzf", "--layout=reverse", "--border", "--height=60%",
                           "--prompt=  AWS profile ❯ ", f"--header=current: {current}",
                           f"--color={FZF_COLORS}"],
                          input="\n".join(profiles), text=True, capture_output=True)
    picked = out.stdout.strip()
    if picked:
        profile_file.write_text(picked)


_REGIONS = ["us-east-1", "us-east-2", "us-west-1", "us-west-2", "eu-west-1",
            "eu-central-1", "ca-central-1", "ap-southeast-2"]


def pick_region(profile: str, current: str):
    need("fzf")
    out = subprocess.run(["fzf", "--layout=reverse", "--border", "--height=50%",
                           "--prompt=  region ❯ ", f"--header=current: {current} ({profile})",
                           f"--color={FZF_COLORS}"],
                          input="\n".join(_REGIONS), text=True, capture_output=True)
    picked = out.stdout.strip()
    if picked:
        (ensure_state() / f"region.{profile}").write_text(picked)


def mb(n) -> str:
    try:
        return str(round((n or 0) / 1048576, 1))
    except Exception:
        return "-"


def ts(value) -> str:
    """AWS timestamp (ISO text, or epoch number) → 'YYYY-MM-DD HH:MM'."""
    if value in (None, "", "-"):
        return "-"
    try:
        if isinstance(value, (int, float)):
            import datetime
            return datetime.datetime.utcfromtimestamp(value).strftime("%Y-%m-%d %H:%M")
        s = str(value).replace("T", " ")
        return s[:16]
    except Exception:
        return "-"


def aws_json(*args, profile=None, region=None):
    """Run an `aws ...` command with --output json and return the parsed JSON, or None + stderr."""
    cmd = ["aws", *args]
    if profile:
        cmd += ["--profile", profile]
    if region:
        cmd += ["--region", region]
    cmd += ["--output", "json"]
    cp = subprocess.run(cmd, capture_output=True, text=True)
    if cp.returncode != 0:
        return None, cp.stderr.strip()
    try:
        return json.loads(cp.stdout or "{}"), ""
    except json.JSONDecodeError as e:
        return None, str(e)
