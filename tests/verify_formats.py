"""Opt-in format aggregation check using the lab's awk with synthetic input only."""

from tools.lab import draw_formats, session


def main():
    lines = [
        "00:trace:loaddll:build_module Loaded private/ddraw.dll",
        "00:trace:loaddll:unload_module Unloaded private/ddraw.dll",
        "00:trace:ddraw:d3d_device3_DrawPrimitive iface a, fvf 0x2c4, vertices private",
        "00:trace:ddraw:d3d_device7_DrawPrimitive iface a, fvf 0x2C4, vertices private",
        "00:trace:ddraw:d3d_device7_DrawIndexedPrimitive iface b, fvf 0x102, vertices private",
        "00:trace:ddraw:d3d_device7_DrawIndexedPrimitive iface b, noformat",
        "00:trace:ddraw:d3d_device3_SetTransform matrix private",
        "00:trace:ddraw:d3d_device7_DrawPrimitiveVB private",
    ] + ["00:trace:ddraw:d3d_device7_EndScene private"] * 61
    cmd = [
        *session.local_docker(),
        "run",
        "--rm",
        "-i",
        "--network=none",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--user=pilot",
        session.IMAGE,
        "awk",
        draw_formats.SUMMARY,
    ]
    result = session.call(cmd, input_data=("\n".join(lines) + "\n").encode("ascii"))
    module, first, next_report, last = result.splitlines()
    assert module == "Module: ddraw.dll"
    for expected, row in ((1, first), (60, next_report), (61, last)):
        assert row.startswith(f"Formats: scenes={expected} draws=3 other=1 transforms=1 ")
        assert sorted(row.split()[5:]) == ["0x102=1", "0x2c4=1", "unknown=1"]
    print("Passed draw format, version forwarding, malformed input and private data checks")


if __name__ == "__main__":
    main()
