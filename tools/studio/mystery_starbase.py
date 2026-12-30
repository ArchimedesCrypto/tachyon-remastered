"""Generate Mystery's recessed port gallery with factory-startup Blender -P.

After export, run in the project Python environment from the repository root:
    python -m tools.studio.scrub clean assets/studies/mystery_starbase/r01/source.blend
    python -c "from tools.studio.ocf_starbases_b import clean_review; clean_review('assets/studies/mystery_starbase/r01/review.png')"
"""

from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio import ocf_starbases_b as base, starbase_docks  # noqa: E402


class Mystery(base.Station):
    def raw(self, finish, vertices, faces, bevel=0):
        if self.group == "IBDOCK" and self.origin[2] > 0:
            points = np.array(vertices, dtype=float)
            x, y, z = points.T
            # Shorten the sloping port wall and all its ribs as one assembly.
            # Leave the canopy, sill lighting and full-width pavement intact.
            if x.max() < -85 and y.max() > 60 and y.min() < 150.1:
                z[:] -= np.maximum(z + 126, 0) * 0.27
                vertices = points
        super().raw(finish, vertices, faces, bevel)


if __name__ == "__main__":
    name = "mystery_starbase"
    stage = base.stage

    def registered_stage(*args):
        with base.probe.retail() as entries:
            parts = base.probe.assemble(entries, "SBASE_M.OCF")
        starbase_docks.register(name, parts)
        return stage(*args)

    with (
        patch.object(base, "Station", Mystery),
        patch.object(base, "stage", registered_stage),
    ):
        base.worker(name, "build")
