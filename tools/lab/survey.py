"""On-demand frame summaries for the lab's OpenGLide build."""

import csv
import io
import math
import re

from .session import CAPTURES, require

COLUMNS = (
    "material",
    "palette",
    "width",
    "height",
    "format",
    "depth",
    "write",
    "blend",
    "batches",
    "triangles",
    "left",
    "top",
    "right",
    "bottom",
    "min_z",
    "max_z",
)


def parse(report):
    require(report.isascii() and len(report) <= 256_000, "Unexpected material report")
    rows = csv.DictReader(io.StringIO(report), delimiter="\t")
    require(tuple(rows.fieldnames or ()) == COLUMNS, "Unknown material report schema")
    result = []
    for row in rows:
        require(
            len(result) < 768 and None not in row and None not in row.values(),
            "Incomplete material report",
        )
        require(
            re.fullmatch("[a-f0-9]{16}", row["material"])
            and re.fullmatch("[a-f0-9]{8}", row["palette"]),
            "Invalid material identifier",
        )
        for key in COLUMNS[2:10]:
            require(re.fullmatch("[0-9]{1,8}", row[key]), "Invalid material counter")
            row[key] = int(row[key])
        require(
            row["width"] <= 256
            and row["height"] <= 256
            and row["format"] <= 15
            and row["write"] <= 1
            and row["blend"] <= 1
            and 0 < row["batches"] <= row["triangles"],
            "Unexpected material fields",
        )
        for key in COLUMNS[10:]:
            row[key] = float(row[key])
            require(math.isfinite(row[key]), "Non-finite material range")
        require(
            row["left"] <= row["right"] and row["top"] <= row["bottom"] and row["min_z"] <= row["max_z"],
            "Invalid material range",
        )
        result.append(row)
    require(result, "No triangles in this frame")
    return result


def survey(desktop, title):
    require(re.fullmatch("[a-z0-9][a-z0-9-]{0,47}", title), "Use a short label for the survey")
    folder = CAPTURES / desktop.name
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / (title + ".tsv")
    require(not path.exists(), "Choose a new survey label")
    report = desktop.run(
        "timeout",
        "12",
        "sh",
        "-ec",
        """
        set -C
        test -f LabSurvey.enabled && test -d /tmp/flight-started ||
            { echo 'Start with --glide --survey and launch first' >&2; exit 1; }
        mkdir /tmp/survey-reader
        trap 'rmdir /tmp/survey-reader' EXIT
        test ! -f LabSurvey.ready && test ! -f LabSurvey.writing
        : > LabSurvey.request
        until test -f LabSurvey.ready; do sleep 0.05; done
        head -c 256001 LabSurvey.ready
        unlink LabSurvey.ready
        """,
        timeout=15,
    )
    # Rewrite only the validated fields. No unstructured driver output is persisted.
    rows = parse(report)
    with path.open("x", encoding="ascii", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=COLUMNS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return path, len(rows)
