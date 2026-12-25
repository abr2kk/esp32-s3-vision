"""Run the Studio catalog on this P6 board via the native USB port. Close serial clients first."""
from io import BytesIO
from pathlib import Path
import sys
import time
from uuid import uuid4
from PIL import Image
from example_catalog import GROUPS
from link import Link, ports

ROOT = Path(__file__).resolve().parent


def run(link, path):
    source = path.read_text(encoding="utf8")
    loops = 10 if path.stem == "05_fast" else 2
    source = source.replace("while True:", f"for _iteration in range({loops}):")
    if "sensor.snapshot(" in source:
        # Check the OV3660 hardware flags as well as the driver's cached value.
        source = source.replace("sensor.skip_frames(",
                                "assert not sensor.get_hmirror() and sensor.__read_reg(0x3821) & 6 == 0\n"
                                "assert not sensor.get_vflip() and sensor.__read_reg(0x3820) & 6 == 0\n"
                                "sensor.skip_frames(", 1)
    temporary = None
    if path.stem == "save":
        temporary = "check_" + uuid4().hex[:12] + ".pgm"
        source = source.replace("demo_gray.pgm", temporary)
        link.execute(f"import os; assert {temporary!r} not in os.listdir()")
    frames = 0
    deadline = time.monotonic() + 12
    try:
        link.program(source)
        for packet in link.receive():
            if time.monotonic() > deadline:
                link.stop()
                raise TimeoutError(path)
            if packet[0] != "frame":
                continue
            _, (fmt, w, h, n, marks), data = packet
            assert len(data) == n
            if fmt == "J":
                with Image.open(BytesIO(data)) as frame:
                    frame.load()
                    assert frame.size == (w, h)
            else:
                assert n == w * h * (2 if fmt == "R" else 1)
            frames += 1
        assert frames >= (2 if "for _iteration" in source and loops == 2 else 1), frames
        if temporary:
            link.execute(f"import os; assert os.stat({temporary!r})[6] >= 19200")
        print("PASS", path.name, frames, fmt, w, h, flush=True)
    finally:
        if temporary:
            link.execute(f"import os\nif {temporary!r} in os.listdir(): os.remove({temporary!r})")


def run_catalog(names):
    # Hardware exercises require different wiring and can drive physical outputs.
    paths = [ROOT / p for _, entries in GROUPS for _, p in entries
             if Path(p).parent.name != "hardware" and (not names or Path(p).stem in names)]
    if not names or "new" in names:
        paths.append(ROOT / "templates/new.py")
    if not paths:
        raise RuntimeError("No matching scripts")
    port, = ports()
    link = Link(port)
    failed = []
    try:
        link.connect()
        assert link.native
        link.reset()
        for path in paths:
            try:
                run(link, path)
            except (RuntimeError, AssertionError, TimeoutError) as exc:
                failed.append(path.stem)
                print("FAIL", path.name, repr(exc), flush=True)
                link.reset()
        link.s.write(b"\x02")
    finally:
        link.close()
    print(len(paths) - len(failed), "/", len(paths), "failed", failed)
    return bool(failed)


if __name__ == "__main__":
    sys.exit(run_catalog(sys.argv[1:]))
