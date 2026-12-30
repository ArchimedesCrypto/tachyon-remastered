"""Runtime projection and hidden WGL checks. No game process required."""
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from tests.test_engine_bridge import FIXTURE, compile_bridge
from tests.test_engine_catalog import archive_path, numbers, table
from tools.glide import engine_catalog as cat, registry
from tools.studio import ocf_probe as probe


def loader(rows):
    x, y, z = rows[:, :3].astype(float).T
    return np.column_stack((x, z, -y)) / 65536


@unittest.skipUnless(archive_path(), "Requires retail metadata")
class Projection(unittest.TestCase):
    def test_runtime(self):
        matrix = np.array([[.8, 0, .6], [.36, .8, -.48], [-.48, .6, .64]])
        total = 0
        errors = np.zeros(2)
        rows = [r for r in table("entries")+table("variants") if ",Single" in r]
        rows += table("assemblies")
        self.assertEqual(len(rows), 148)
        with probe.retail() as entries, patch.object(probe, "xyz", loader):
            for row in rows:
                source, name, _ = re.findall('"([^"]+)"', row)
                v = cat.near("galspan_carrier" if name == "zeus_carrier" else name)
                total += len(v)
                basis, offset, *_ = [numbers(a).astype("f").astype(float)
                                     for a in re.findall(r"\{([^{}]+)\}", row)]
                if source.endswith(".OCF"):
                    basis = np.diag(basis)
                else:
                    basis = basis.reshape(3, 3)
                if name in ("relay", "mega_gate"):
                    from tools.studio.tcg_gates_faithful import assembled_closed_reference
                    ref = assembled_closed_reference(entries, source).reshape(-1, 3)
                elif name in cat.FLY or name == "claw_fighter" or source in cat.world.NPC_HULLS or name in ("independent_piranha", "hajod_barracuda"):
                    p, _, f, ids, mats = probe.model(entries[source], None)[0][0]
                    opaque = np.array([bool(t) and not flags & 0x2000 for t, _, _, flags in mats])
                    ref = p[f[opaque[ids]]].reshape(-1, 3)
                else:
                    ref = cat.world.reference(entries, source).reshape(-1, 3)
                span = np.ptp(ref, axis=0)
                if name in ("relay", "mega_gate"):
                    target = v * (2 if name == "relay" else 4)
                elif name in cat.FLY and source not in cat.world.NPC_HULLS:
                    target = v @ cat.fleet_basis(name, v, ref).T
                    target += cat.center(ref) - cat.center(target)
                else:
                    size = np.ptp(v, axis=0)
                    scale = np.divide(span, size, where=span >= .001*span.max(),
                                      out=np.full(3, np.linalg.norm(span)/np.linalg.norm(size)))
                    target = v * scale
                    target += cat.center(ref) - cat.center(target)
                mapped = v @ basis.T + offset
                depth = 2*np.linalg.norm(span)
                translation = [.06*depth, -.04*depth, depth] - matrix @ cat.center(ref)

                def project(points):
                    camera = points @ matrix.T + translation
                    return [320, 240] + camera[:, :2]*[480, -480]/camera[:, 2:]

                actual = project(mapped)
                for j, points in enumerate((target, np.rint(target*65536)/65536)):
                    error = np.abs(actual-project(points)).max()
                    self.assertLess(error, .05, name)
                    errors[j] = max(errors[j], error)
                if source in ("ORION.PAK", "DRONE.PAK", "EBEACON.PAK", "STARGATE.PAK"):
                    axis = 1 if source == "EBEACON.PAK" else 2
                    self.assertGreater(basis[axis, axis], .99*np.linalg.norm(basis[:, axis]))
        self.assertEqual(total, 11272232)
        print("Max floating and fixed projection errors", errors)


PROOF = FIXTURE.split("    SetEnvironmentVariableA")[0] + r"""
    presentation::WorldView view(false,false);
    glViewport(0,0,640,480);
    FILE* out=fopen("pixels.rgb","wb");
    CHECK(out);
    for (auto& frame:catalog::assemblies) {
        Asset asset=assemblyAsset(frame,nullptr);
        for (int k=0;k<3;++k) {
            CHECK(asset.axes[k*4]==frame.scale[k]);
            CHECK(asset.offset[k]==frame.offset[k]);
        }
    }
    for (auto name:{"ORION","EBEACON","DRONE","ROIDK"}) {
        const auto& e=*catalog::find(name);
        Instance i={1,1,1,{},{.6f,-.32f,-.733212f,0,.916515f,-.4f,.8f,.24f,.549909f},
                    320,240,1100,1,16000};
        CHECK(single(e,i.asset));
        float span=0;
        for (int k=0;k<3;k++) {
            span=(std::max)(span,e.retailMax[k]-e.retailMin[k]);
            for (int j=0;j<3;j++)
                i.pos[j]-=i.mat[k*3+j]*(e.retailMax[k]+e.retailMin[k])*.5f;
        }
        i.pos[2]+=span*2.9f;
        glEnable(GL_COLOR_SUM);
        glEnable(0x8DB9);
        glDisable(GL_CULL_FACE);
        for (int pass=0;pass<2;pass++) {
            glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
            draw(i);
            CHECK(glIsEnabled(GL_COLOR_SUM));
            CHECK(glIsEnabled(0x8DB9));
            CHECK(!glIsEnabled(GL_CULL_FACE));
            GLint unit;
            glGetIntegerv(GL_ACTIVE_TEXTURE,&unit);
            CHECK(unit==GL_TEXTURE0 && glGetError()==GL_NO_ERROR);
            static BYTE pixels[480*640*3];
            glReadPixels(0,0,640,480,GL_RGB,GL_UNSIGNED_BYTE,pixels);
            CHECK(fwrite(pixels,1,sizeof pixels,out)==sizeof pixels);
            i.pos[0]*=-1;
            for (int k=0;k<9;k+=3) i.mat[k]*=-1;
        }
    }
    fclose(out);
    return 0;
}
"""


@unittest.skipUnless(os.name == "nt", "requires WGL")
class Lighting(unittest.TestCase):
    def test_wgl(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            exe = root / "lighting.exe"
            compile_bridge(root, PROOF, exe)
            for name in ("kite", "training_beacon", "bora_miner", "asteroid_field_k"):
                (root / cat.FILES[name]).write_bytes(registry.pack_study(name))
            images = []
            for setting in (128, 67):
                (root / "space.sav").write_bytes(bytes(220)+setting.to_bytes(4, "little"))
                subprocess.run([exe], cwd=root, check=True, timeout=60)
                pixels = np.fromfile(root / "pixels.rgb", "u1").reshape(4, 2, 480, 640, 3)
                for normal, reflected in pixels:
                    self.assertGreater(normal.mean(), 1)
                    self.assertGreater(reflected.mean(), 1)
                images.append(np.hstack(pixels[:, 0, ::-1]))
            np.testing.assert_allclose(images[1], images[0]*.90134, atol=2)
            if os.environ.get("OPTIONB4A_PROOF"):
                from PIL import Image, ImageDraw
                proof = Image.fromarray(np.vstack(images))
                labels = ImageDraw.Draw(proof)
                for j, setting in enumerate((128, 67)):
                    for k, name in enumerate(("Orion", "Training Beacon", "Bora Miner", "Asteroid")):
                        labels.text((640*k+16, 480*j+12), f"{name}   /   {setting}", fill="white", font_size=20)
                path = Path(".local/starbase-review/optionb4a_lighting_orientation_check.png")
                path.parent.mkdir(parents=True, exist_ok=True)
                proof.save(path)
