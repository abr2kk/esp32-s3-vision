"""Collect the P6 source and firmware release without local caches, captures or user files."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parent
base = root.parent
out = root / "out"
files = [root / name for name in (
    "build.ps1", "check_board.py", "micropython.cmake", "pack.py", "prepare.py",
    "qstr.cmake", "qstr.py", "README.md", "requirements.txt", "run_board.py",
    "test_smooth.c", "usb_filter.py", "test_p6.py", "lab_table.py", "usb_bars.py", "usb_image.py", "usb_rates.py", "usb_qqvga.py", "sensor.c", "vision_image.c", "test_pixels.c", "sources.json", "test_pack.py", "test_reference.py")]
files += [base / name for name in ("studio.py", "threshold.py", "test_threshold.py", "test_threshold_usb.py", "test_hardware.py", "device.py", "link.py", "widgets.py",
    "templates/new.py", "example_catalog.py", "test_examples.py", "test_examples_usb.py", "docs/示例索引.md",
    "test_device.py", "test_p1_host.py", "test_studio.py", "test_p1_usb.ps1",
    "build.ps1", "Start.cmd", "requirements.txt", "README.md", "board/sensor.py",
    "docs/API参考.md", "docs/开发计划.md", "docs/测试记录.md")]
for folder, pattern in ((base/"examples_api","*/*.py"), (root,"vision_*.h"), (base/"examples_p6","*.py"), (base/"examples_fast","*.py"), (root/"tests","*.py"), (root/"board","*"), (base/"examples_p1","*.py"), (base/"examples_p2","*.py"),
                        (out,"s3-vision-p6-*.bin"), (out,"s3-vision-p6-*.sha256")):
    files.extend(p for p in folder.glob(pattern) if p.is_file())
for name in ("app", "16MiB"):
    path = out/f"s3-vision-p6-{name}.bin"
    if sha256(path.read_bytes()).hexdigest() != path.with_suffix(".sha256").read_text().split()[0]:
        raise RuntimeError(name)
target = out/"s3-vision-p6.zip"
with ZipFile(target, "w", ZIP_DEFLATED) as z:
    for notice in ("micropython-1.29.0/LICENSE","micropython-camera-API-0.8.0/LICENSE",
                   "components/esp32-camera/LICENSE","components/espressif__esp_jpeg/license.txt"):
        z.write(root/"work"/notice, "licenses/"+notice)
    for path in files + [Path(__file__).resolve()]:
        z.write(path, path.relative_to(base))
with ZipFile(target) as z:
    if z.testzip() is not None:
        raise RuntimeError("archive integrity")
    print(len(z.namelist()), "files", target.stat().st_size, "bytes")
