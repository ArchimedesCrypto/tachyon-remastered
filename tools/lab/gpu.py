"""Prove x86 OpenGL drawing in a hidden native window and in the WSL GPU lab."""

import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from time import monotonic, sleep

from tools.probe import compiler_environment
from .session import Desktop, DESKTOP, call, require, start_args


def build(directory):
    env = compiler_environment()
    compiler = shutil.which("cl.exe", path=env["PATH"])
    if compiler is None:
        raise FileNotFoundError("x86 Visual Studio C++ tools are required")
    source = Path(__file__).resolve().parents[1] / "lab_gpu_probe.cpp"
    binary = directory / "smoke.exe"
    subprocess.run(
        [
            compiler,
            "/nologo",
            "/W4",
            "/MT",
            "/O2",
            "/EHsc",
            "/std:c++17",
            f"/Fe:{binary}",
            str(source),
            "opengl32.lib",
            "gdi32.lib",
            "user32.lib",
        ],
        env=env,
        cwd=directory,
        check=True,
        timeout=60,
    )
    return binary


def measure(binary):
    print("Native Windows")
    print(call([str(binary)]).strip())
    desk = Desktop("probe-" + os.urandom(5).hex())
    files = {f"{DESKTOP}/smoke.exe": binary}
    args = start_args(desk.docker, desk.name, files, gpu=True)
    identifier = call(args, timeout=90).strip()
    require(re.fullmatch("[a-f0-9]{64}", identifier), "No test container ID")
    try:
        desk.connect(files)
        require(desk.id == identifier and desk.gpu, "Unexpected test desktop")
        end = monotonic() + 15
        while desk.run("sh", "-ec", "xdpyinfo >/dev/null 2>&1 || echo waiting").strip():
            require(monotonic() < end, "Xvfb did not start")
            sleep(0.2)
        desk.run("env", "WINEDLLOVERRIDES=mscoree,mshtml=", "wineboot", "--init", timeout=90)
        result = desk.run("wine", "./smoke.exe", timeout=45).strip()
        print("WSL desktop")
        print(result)
        require("Renderer: D3D12 (" in result, "The 32-bit probe did not report a D3D12 device")
        require("x86 colour and background: pass" in result, "The triangle test did not finish")
    finally:
        call([*desk.docker, "stop", "-t", "2", identifier], timeout=45)


def main():
    with tempfile.TemporaryDirectory(prefix="glide-smoke-") as path:
        measure(build(Path(path).resolve()))


if __name__ == "__main__":
    main()
