"""Fixed public sources. The game installation is never an input to this build."""

from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from pathlib import Path, PurePosixPath
import re
import tarfile
import tempfile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2] / ".local" / "glide"
REVISION = "ad9a3ddbf17b42e73fa7fbae09bceef1ebddcd92"


@dataclass(frozen=True)
class Source:
    name: str
    url: str
    size: int
    digest: str

    def verify(self, data):
        if len(data) != self.size or sha256(data).hexdigest() != self.digest:
            raise ValueError(f"Source size or SHA-256 mismatch for {self.name}")
        return data

    def read(self, cache, fetch):
        target = cache / self.name
        if target.exists():
            with target.open("rb") as stream:
                return self.verify(stream.read(self.size + 1))
        if not fetch:
            raise FileNotFoundError(f"Missing {self.name}. Run python -m tools.glide build --fetch once")
        with urlopen(self.url, timeout=45) as response:
            data = self.verify(response.read(self.size + 1))
        target.parent.mkdir(exist_ok=True, parents=True)
        with tempfile.TemporaryDirectory(dir=cache) as work:
            temp = Path(work) / "verified"
            temp.write_bytes(data)
            temp.replace(target)
        return data


ARCHIVE = Source(
    "openglide.tar.gz",
    f"https://codeload.github.com/voyageur/openglide/tar.gz/{REVISION}",
    429638,
    "8d9480b2f947f8228257ad246e8f83a1fd40e1400a8a06b9d64d9827e98b2f10",
)
HEADERS = (
    Source(
        "GL/glext.h",
        "https://raw.githubusercontent.com/KhronosGroup/OpenGL-Registry/"
        "6af574a14089ccfee87efe230ebcdd8742859813/api/GL/glext.h",
        862819,
        "d7b6f15b1bb209e08bd6ada36983f8bb40429e66c24083aa2474d55205d97047",
    ),
    Source(
        "KHR/khrplatform.h",
        "https://raw.githubusercontent.com/KhronosGroup/EGL-Registry/"
        "aa39a34729e6d20b0b982e279c351976a5c91075/api/KHR/khrplatform.h",
        11131,
        "7b1e01aaa7ad8f6fc34b5c7bdf79ebf5189bb09e2c4d2e79fc5d350623d11e83",
    ),
)
PINS = {source.name: source.digest for source in (ARCHIVE, *HEADERS)}


def unpack(data, directory):
    """Copy only regular build inputs from a verified archive into a fresh directory."""
    prefix = f"openglide-{REVISION}/"
    paths = set()
    with tarfile.open(fileobj=BytesIO(data), mode="r:gz") as archive:
        for item in archive:
            if item.isdir():
                continue
            if not item.name.startswith(prefix):
                raise ValueError("Unexpected archive root")
            name = item.name[len(prefix) :]
            if not re.fullmatch(
                r"(?:platform/(?:windows/)?)?[A-Za-z0-9_]+\.(?:cpp|h)|"
                r"LICENSE|OpenGLid\.ini|splash\.dat",
                name,
            ):
                continue
            if not item.isfile() or item.size > 2_000_000 or name.lower() in paths:
                raise ValueError(f"Unexpected source entry {name}")
            paths.add(name.lower())
            path = directory / PurePosixPath(name)
            path.parent.mkdir(parents=True, exist_ok=True)
            with archive.extractfile(item) as source, path.open("xb") as target:
                target.write(source.read())
    if not {"license", "openglid.ini", "glide.cpp", "platform/windows/window.cpp"} <= paths:
        raise ValueError("Incomplete OpenGLide sources")


def prepare(directory, fetch):
    from .typeface import embed

    cache = ROOT / "sources" / REVISION
    unpack(ARCHIVE.read(cache, fetch), directory)
    embed(directory, fetch)
    for source in HEADERS:
        data = source.read(cache, fetch)
        path = directory / source.name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as target:
            target.write(data)
