"""Run only in Blender background mode with auto-execution disabled."""

import json
from pathlib import Path
import sys

import bpy


def clear_path(owner, attribute, value):
    # Blender serializes entire fixed-size C buffers. A shorter assignment alone
    # leaves fragments of the former path after the terminating NUL.
    fill = b"_" if isinstance(value, bytes) else "_"
    setattr(owner, attribute, fill * 1023)
    setattr(owner, attribute, value)


def inspect(source, output):
    if bpy.app.version != (3, 3, 1):
        raise ValueError("Expected Blender 3.3.1")
    if "FINISHED" not in bpy.ops.wm.open_mainfile(filepath=source, use_scripts=False):
        raise ValueError("Blender could not open the input")
    issues = []
    if bpy.data.libraries:
        issues.append("linked library")
    for image in bpy.data.images:
        if image.source in {"GENERATED", "VIEWER"}:
            continue
        if output and not image.packed_file and not issues:
            image.pack()
        if not image.packed_file:
            issues.append("unpacked texture")
        elif output:
            relative = "//" + bpy.path.basename(image.filepath.replace("\\", "/"))
            clear_path(image, "filepath_raw", relative)
            for packed in image.packed_files:
                clear_path(packed, "filepath", relative)
    if output and not issues:
        bpy.ops.file.make_paths_relative()
        for scene in bpy.data.scenes:
            clear_path(scene.render, "filepath", "//")
        for text in bpy.data.texts:
            clear_path(text, "filepath", "")
        for screen in bpy.data.screens:
            for area in screen.areas:
                for space in area.spaces:
                    if space.type == "FILE_BROWSER" and space.params:
                        clear_path(space.params, "directory", b"//")
        bpy.context.preferences.filepaths.save_version = 0
        result = bpy.ops.wm.save_as_mainfile(
            filepath=output, compress=True, relative_remap=False
        )
        if "FINISHED" not in result:
            raise ValueError("Blender could not save the candidate")
    return sorted(set(issues))


report, output, *sources = sys.argv[sys.argv.index("--") + 1 :]
results = [inspect(source, output) for source in sources]
Path(report).write_text(json.dumps(results))
