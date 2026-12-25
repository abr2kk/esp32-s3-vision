"""Preview regression on a stationary, evenly lit neutral scene. No images saved."""
import io
from statistics import mean, pstdev
from time import perf_counter
from PIL import Image, ImageStat
from usb_rates import Link, ports


def sample(link, fast, fps, count=120):
    link.reset()
    link.program(f"""
import sensor
sensor.reset()
sensor.set_pixformat(sensor.JPEG)
sensor.set_framesize(sensor.QQVGA)
sensor.set_fast_mode({fast})
sensor.set_framerate({fps})
sensor.set_quality(82)
sensor.skip_frames(time=400)
sensor.set_vflip(enable=False)
sensor.skip_frames(time=800)
for i in range({count}):
    sensor.snapshot().show()
""")
    stamps, rgb, luminance, green = [], [], [], []
    for event in link.receive():
        if event[0] != 'frame':
            continue
        _, meta, data = event
        assert meta[:3] == ["J", 160, 120]
        with Image.open(io.BytesIO(data)) as im:
            assert im.size == (160, 120) and im.format == "JPEG"
            r, g, b = ImageStat.Stat(im).mean
            rgb.append((r, g, b))
            luminance.append(ImageStat.Stat(im.convert('L')).mean[0])
            green.append(g - (r+b)/2)
        stamps.append(perf_counter())
    assert len(stamps) == count
    print('fast', fast, 'cap', fps, 'frames', count,
          'FPS', round((count-1)/(stamps[-1]-stamps[0]), 2),
          'RGB', [round(mean(channel), 2) for channel in zip(*rgb)],
          'Y mean/sd', round(mean(luminance), 2), round(pstdev(luminance), 2),
          'green excess mean/max', round(mean(green), 2), round(max(green), 2),
          flush=True)


if __name__ == '__main__':
    link = Link(ports()[0])
    try:
        print(link.connect(), flush=True)
        for fast, fps in ((True, 30), (True, 0), (True, 60), (False, 0), (True, 30)):
            sample(link, fast, fps)
        link.s.write(b'\x02')
    finally:
        link.close()
