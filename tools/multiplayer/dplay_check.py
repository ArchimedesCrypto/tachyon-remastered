"""Read-only check for the 32-bit DirectPlay runtime and TCP/IP provider."""

import os
from pathlib import Path


def check():
    if os.name != "nt":
        return ["This diagnostic requires Windows."]
    import winreg

    windows = Path(os.environ["SystemRoot"])
    system = windows / "SysWOW64"
    if not system.is_dir():
        system = windows / "System32"
    issues = [f"Missing x86 {name}" for name in ("dplayx.dll", "dpwsockx.dll")
              if not (system / name).is_file()]
    key = r"SOFTWARE\Microsoft\DirectPlay\Service Providers\Internet TCP/IP Connection For DirectPlay"
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key, 0,
                             winreg.KEY_READ | winreg.KEY_WOW64_32KEY) as provider:
            path = winreg.QueryValueEx(provider, "Path")[0]
            if Path(path).name.lower() != "dpwsockx.dll":
                issues.append("Unexpected x86 DirectPlay TCP/IP provider")
    except OSError:
        issues.append("Cannot read x86 DirectPlay TCP/IP registration")
    return issues


def main():
    issues = check()
    if not issues:
        print("Found 32-bit DirectPlay files and TCP/IP registration.")
        return 0
    print(*issues, sep="\n")
    if os.name == "nt":
        print("Open Turn Windows features on or off, expand Legacy Components, "
              "enable DirectPlay and select OK. Restart if prompted, then rerun this check.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
