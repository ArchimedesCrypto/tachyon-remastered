"""Build an original Blender gauge and test its geometry on an isolated 32-bit renderer."""

import argparse
import json
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

TOOLS = Path(__file__).resolve().parent


def expect(ok, message):
    if not ok:
        raise ValueError(message)


def unpack_glb(data: bytes):
    """A deliberately small reader for our two-chunk, embedded GLB fixture."""
    expect(len(data) >= 28, "Truncated GLB")
    magic, version, total = struct.unpack_from("<4sII", data)
    expect((magic, version, total) == (b"glTF", 2, len(data)), "Invalid GLB header")
    offset = 12
    chunks = []
    for expected in (b"JSON", b"BIN\0"):
        expect(offset + 8 <= total, "Missing GLB chunk header")
        size, kind = struct.unpack_from("<I4s", data, offset)
        offset += 8
        expect(kind == expected and not size % 4 and offset + size <= total, "Invalid GLB chunk")
        chunks.append(data[offset : offset + size])
        offset += size
    expect(offset == total, "Unexpected GLB data")
    return json.loads(chunks[0]), chunks[1]


def accessor(doc, binary, index, kind):
    expect(type(index) is int and 0 <= index < len(doc["accessors"]), "Invalid accessor index")
    a = doc["accessors"][index]
    expect(
        type(a["bufferView"]) is int and 0 <= a["bufferView"] < len(doc["bufferViews"]),
        "Invalid buffer view index",
    )
    view = doc["bufferViews"][a["bufferView"]]
    formats = {
        ("VEC3", 5126): "<fff",
        ("VEC2", 5126): "<ff",
        ("SCALAR", 5123): "<H",
        ("SCALAR", 5125): "<I",
    }
    fmt = formats.get((kind, a["componentType"]))
    expect(
        fmt and a["type"] == kind and "sparse" not in a and not a.get("normalized"),
        "Unexpected accessor format",
    )
    record = struct.Struct(fmt)
    stride = view.get("byteStride", record.size)
    base, size = view.get("byteOffset", 0), view["byteLength"]
    count, offset = a["count"], a.get("byteOffset", 0)
    expect(
        all(type(v) is int for v in (base, size, stride, count, offset)),
        "Expected integer accessor fields",
    )
    expect(view["buffer"] == 0 and 0 <= base <= base + size <= len(binary), "Invalid buffer view")
    expect(
        count > 0
        and record.size <= stride <= 252
        and (stride % 4 == 0 if "byteStride" in view else True)
        and (base + offset) % (2 if a["componentType"] == 5123 else 4) == 0
        and offset >= 0
        and offset + (count - 1) * stride + record.size <= size,
        "Invalid accessor bounds",
    )
    return [record.unpack_from(binary, base + offset + n * stride) for n in range(count)]


def close(values, expected, label):
    expect(
        len(values) == len(expected)
        and all(math.isclose(x, y, abs_tol=1e-5) for x, y in zip(values, expected)),
        label,
    )


def fixture_geometry(data: bytes) -> bytes:
    doc, binary = unpack_glb(data)
    expect(doc["asset"]["version"] == "2.0" and len(doc["buffers"]) == 1, "Expected a glTF 2.0 fixture")
    buffer = doc["buffers"][0]
    expect(
        "uri" not in buffer and 0 <= len(binary) - buffer["byteLength"] <= 3, "Expected embedded data"
    )
    nodes = doc["nodes"]
    (root_index,) = doc["scenes"][doc["scene"]]["nodes"]
    root = nodes[root_index]
    expect(root["name"] == "ProbePlate", "Missing root")
    expect(
        not ({"matrix", "translation", "rotation", "scale"} & root.keys()), "Unexpected root transform"
    )
    children = {nodes[i]["name"]: nodes[i] for i in root["children"]}
    expect(set(children) == {"Port", "Forward"}, "Missing attachment marker")
    close(children["Port"]["translation"], (-0.5, 0.25, 0.125), "Port axis or scale changed")
    close(children["Forward"]["translation"], (0, 0, 1), "Forward axis changed")

    (primitive,) = doc["meshes"][root["mesh"]]["primitives"]
    expect(primitive.get("mode", 4) == 4, "Expected triangles")
    material = doc["materials"][primitive["material"]]
    expect(material["name"] == "ProbeFinish", "Material binding changed")
    pbr = material["pbrMetallicRoughness"]
    close(pbr["baseColorFactor"], (0.2, 0.55, 0.9, 1), "Base color changed")
    close([pbr["metallicFactor"], pbr["roughnessFactor"]], (0.55, 0.42), "Material factors changed")
    points = accessor(doc, binary, primitive["attributes"]["POSITION"], "VEC3")
    normals = accessor(doc, binary, primitive["attributes"]["NORMAL"], "VEC3")
    indices = accessor(doc, binary, primitive["indices"], "SCALAR")
    expect(len(points) == len(normals) and len(indices) == 48, "Expected normals and 16 triangles")
    expect(all(math.isfinite(c) for p in points for c in p), "Non-finite vertex")
    expect(all(abs(math.hypot(*v) - 1) < 1e-4 for v in normals), "Invalid normal")
    expect(all(i < len(points) for (i,) in indices), "Index outside vertex buffer")
    close([min(axis) for axis in zip(*points)], (-0.75, -0.5, -0.125), "Minimum extent changed")
    close([max(axis) for axis in zip(*points)], (0.75, 0.5, 0.125), "Maximum extent changed")
    return b"".join(struct.pack("<fff", *points[i]) for (i,) in indices)


def blender_path(explicit=None):
    given = explicit or os.environ.get("BLENDER_EXE")
    if given:
        found = Path(given).expanduser().resolve()
        if not found.is_file():
            raise FileNotFoundError("Check --blender or BLENDER_EXE")
        return found
    if found := shutil.which("blender"):
        return Path(found)
    base = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
    candidates = sorted((base / "Blender Foundation").glob("Blender */blender.exe"))
    if candidates:
        return candidates[-1]
    raise FileNotFoundError("Supply --blender PATH to the Blender executable")


def compiler_environment():
    if os.name != "nt":
        raise OSError("The Direct3D probe requires Windows. Use --export-only for Blender alone.")
    installer = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"))
    vswhere = installer / "Microsoft Visual Studio/Installer/vswhere.exe"
    if not vswhere.is_file():
        raise FileNotFoundError(
            "Visual Studio Installer not found. Use Build Tools with x86 C++ and Windows SDK."
        )
    query = [
        str(vswhere),
        "-latest",
        "-products",
        "*",
        "-requires",
        "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
        "-property",
        "installationPath",
        "-utf8",
    ]
    install = subprocess.check_output(query, encoding="utf-8-sig").strip()
    setup = Path(install) / "VC/Auxiliary/Build/vcvarsamd64_x86.bat"
    if not install or not setup.is_file():
        raise FileNotFoundError("Missing MSVC x86 cross compiler")
    # Get the local Developer Command Prompt environment in a child only.
    env = os.environ.copy()
    env["PATH"] = str(vswhere.parent) + os.pathsep + env["PATH"]
    output = subprocess.check_output(
        [os.environ["COMSPEC"], "/d", "/u", "/c", "call", str(setup), ">nul", "&&", "set"],
        env=env,
        encoding="utf-16le",
    )
    return {
        line.partition("=")[0].upper(): line.partition("=")[2]
        for line in output.splitlines()
        if "=" in line and not line.startswith("=")
    }


def run(blender, folder, export_only, warp):
    glb = folder / "plate.glb"
    subprocess.run(
        [
            str(blender),
            "--background",
            "--factory-startup",
            "--disable-autoexec",
            "--python-exit-code",
            "1",
            "--python",
            str(TOOLS / "blender_fixture.py"),
            "--",
            str(glb),
        ],
        cwd=folder,
        check=True,
        timeout=120,
    )
    points = fixture_geometry(glb.read_bytes())
    print("PASS: GLB, 16 triangles, normals, material, axis conversion and two markers.", flush=True)
    if export_only:
        return
    env = compiler_environment()
    compiler = shutil.which("cl.exe", path=env["PATH"])
    if not compiler:
        raise FileNotFoundError("MSVC was not found in the developer environment")
    (folder / "plate.bin").write_bytes(points)
    subprocess.run(
        [
            compiler,
            "/nologo",
            "/std:c++17",
            "/EHsc",
            "/W4",
            "/WX",
            "/MT",
            "/O2",
            "/utf-8",
            str(TOOLS / "device_probe.cpp"),
            "/Fe:device_probe.exe",
            "/link",
            "d3d11.lib",
            "d3dcompiler.lib",
            "dxgi.lib",
        ],
        cwd=folder,
        env=env,
        check=True,
        timeout=120,
    )
    executable = str(folder / "device_probe.exe")
    subprocess.run([executable] + (["--warp"] if warp else []), cwd=folder, check=True, timeout=60)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender", type=Path, help="Override the Blender executable")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--export-only", action="store_true", help="Test Blender without requiring MSVC")
    mode.add_argument("--warp", action="store_true", help="Use the Windows software rasterizer")
    args = parser.parse_args(argv)
    try:
        blender = blender_path(args.blender)
        with tempfile.TemporaryDirectory(prefix="tachyon-probe-") as folder:
            run(blender, Path(folder), args.export_only, args.warp)
    except (OSError, ValueError, KeyError, IndexError, struct.error, subprocess.SubprocessError) as exc:
        print(f"Probe failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
