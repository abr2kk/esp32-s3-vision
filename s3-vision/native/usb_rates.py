"""Measure delivered JPEGs including host decoding, over native USB only."""
import io
from pathlib import Path
import sys
from time import perf_counter
from statistics import median
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from link import Link, ports

def run(link, fast, size, width, height, n):
    link.reset()
    link.program(f"""
import sensor
sensor.reset()
sensor.set_pixformat(sensor.JPEG)
sensor.set_framesize(sensor.{size})
sensor.set_quality(82)
if {fast}:
    sensor.set_fast_mode(True)
sensor.skip_frames(15)
for i in range({n+11}):
    sensor.snapshot().show()
""")
    stamp, sizes = [], []
    deadline = perf_counter()+120
    for event in link.receive():
        if perf_counter() > deadline:
            raise TimeoutError(size)
        if event[0] != "frame":
            continue
        _, meta, data = event
        assert meta[:3] == ["J", width, height]
        with Image.open(io.BytesIO(data)) as img:
            img.load()
            assert img.size == (width, height)
        stamp.append(perf_counter())
        sizes.append(len(data))
    assert len(stamp) == n+11
    stamp = stamp[10:]
    dt = sorted(1000*(b-a) for a,b in zip(stamp,stamp[1:]))
    print(fast, size, n, round(n/(stamp[-1]-stamp[0]),2), "fps, bytes", round(sum(sizes[11:])/n),
          "ms median/p95", round(median(dt),2), round(dt[(95*n-1)//100],2),flush=True)

if __name__ == "__main__":
    l = Link(ports()[0])
    try:
        print(l.connect(),flush=True)
        l.reset()
        fast_ok = l.execute("import sensor; print(hasattr(sensor,'set_fast_mode'))").strip()==b"True"
        for fast in ([False,True] if fast_ok else [False]):
            for entry in (("QQVGA",160,120), ("QVGA",320,240), ("VGA",640,480)):
                run(l, fast, *entry, int(sys.argv[1]) if len(sys.argv)>1 else 300)
        l.s.write(b"\x02")
    finally:
        l.close()
