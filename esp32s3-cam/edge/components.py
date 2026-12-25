"""Restore the specific ESP-IDF component releases used for this board."""
import hashlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1] / "private" / "components"
VERSIONS = {
    "coco_detect": "0.4.3",
    "esp-dl": "3.3.17",
    "dl_fft": "0.8.0",
    "esp_new_jpeg": "1.0.2",
    "esp_jpeg": "1.3.2",
    "esp32-camera": "2.2.0",
    "mdns": "1.16.0",
}


def fetch(url):
    with urlopen(url, timeout=120) as response:
        return response.read()


def install(name, version):
    target = ROOT / name
    if target.exists():
        if not (target / "CMakeLists.txt").is_file():
            raise RuntimeError(f"Check incomplete local folder {target}")
        print(f"Using existing {target}")
        return
    registry = json.loads(fetch("https://components.espressif.com/api/components/espressif/" + name))
    release = next(row for row in registry["versions"] if row["version"] == version)
    files = json.loads(fetch(release["checksums"]))["files"]
    if not files:
        raise ValueError(f"Missing checksums for {name}")
    with TemporaryDirectory(dir=ROOT) as tmp, ZipFile(io.BytesIO(fetch(release["url"]))) as archive:
        staging = Path(tmp) / name
        for entry in files:
            out = (staging / entry["path"]).resolve()
            if not out.is_relative_to(staging):
                raise ValueError(entry["path"])
            raw = archive.read(entry["path"])
            if hashlib.sha256(raw).hexdigest() != entry["hash"]:
                raise ValueError(f"Bad checksum for {entry['path']}")
            out.parent.mkdir(exist_ok=True, parents=True)
            out.write_bytes(raw)
        staging.rename(target)
    print(f"Installed {name} {version}")


if __name__ == "__main__":
    ROOT.mkdir(parents=True, exist_ok=True)
    for component, pinned in VERSIONS.items():
        install(component, pinned)
