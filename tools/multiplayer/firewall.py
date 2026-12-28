"""Read-only diagnostics and opt-in PowerShell instructions for Windows."""

import ntpath
from pathlib import Path
import re
import subprocess
import sys


TITLE = "Tachyon Remastered Multiplayer"
OTHER_OS = "Windows Firewall does not apply here. Check local UDP 2766 for direct hosting."


def commands(game_dir):
    """Return add and remove scripts. Never execute them or request elevation."""
    if sys.platform != "win32":
        return OTHER_OS, ""
    exe = str(Path(game_dir).resolve() / "space.exe")
    if any(c in exe for c in "\r\n\x00‘’‚‛"):
        raise ValueError("Unsupported character in game path")
    exe = exe.replace("'", "''")
    add, remove = [], []
    for direction in ("Inbound", "Outbound"):
        name = f"TachyonRemastered-Multiplayer-UDP2766-{direction}"
        add.append(
            f"New-NetFirewallRule -Name '{name}' -DisplayName '{TITLE}' "
            f"-Direction {direction} -Action Allow -Profile Private "
            f"-Program '{exe}' -Protocol UDP -LocalPort 2766"
        )
        remove.append(f"Remove-NetFirewallRule -Name '{name}'")
    return "\n".join(add), "\n".join(remove)


def parse_rules(output, program):
    """Return matching directions or None for an unrecognized netsh locale."""
    found = set()
    blocks = re.split(r"(?im)^\s*Rule Name\s*:", output)
    if len(blocks) == 1 and "no rules match" not in output.lower():
        return None
    for block in blocks[1:]:
        rule = {key.lower().strip(): value.strip() for key, value in
                re.findall(r"(?m)^([^:\r\n]+):(.*)$", block)}
        direction = rule.get("direction", "").lower()
        if (direction in ("in", "out")
                and rule.get("enabled", "").lower() == "yes"
                and rule.get("action", "").lower() == "allow"
                and rule.get("protocol", "").lower() == "udp"
                and "2766" in rule.get("localport", "").replace(" ", "").split(",")
                and ntpath.normcase(rule.get("program", "")) == ntpath.normcase(program)):
            found.add(direction)
    return found


def check(game_dir):
    if sys.platform != "win32":
        return OTHER_OS
    try:
        result = subprocess.run(
            ["netsh.exe", "advfirewall", "firewall", "show", "rule", "name=all", "verbose"],
            capture_output=True, text=True, errors="replace", timeout=8,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"Firewall check unavailable ({exc})"
    matches = parse_rules(result.stdout, str(Path(game_dir).resolve() / "space.exe"))
    if matches is None or result.returncode:
        return "Unknown. Check UDP 2766 manually in Windows Firewall."
    return "UDP 2766  •  " + "  /  ".join(
        f"{label} {'found' if key in matches else 'missing'}"
        for key, label in (("in", "Inbound"), ("out", "Outbound"))
    )
