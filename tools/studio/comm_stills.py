"""Run python -m tools.studio.comm_stills to stage stills and the private comparison."""
from PIL import Image

from tools.glide import portraits, shipyard_views


def render():
    out = shipyard_views.ROOT / "comm_stills/r01"
    out.mkdir(parents=True, exist_ok=True)
    for name, frame in portraits.STILLS.items():
        # The approved frame already includes the 4x CRT aperture and bezel.
        with Image.open(portraits.ROOT / (frame.lower() + ".png")) as source:
            if source.mode != "RGBA" or source.size != (512, 512):
                raise ValueError(frame)
            plate = Image.new("RGBA", source.size)
            plate.alpha_composite(source)
            plate.save(out / (name.lower() + ".png"))


if __name__ == "__main__":
    render()
    shipyard_views.proof("comm_stills", shipyard_views.STILLS, "portrait-study", 3)
