# Run on the board via raw REPL. No filesystem writes or image transmission.
import sensor, gc, time, hashlib

def check(ok, msg):
    if not ok:
        raise RuntimeError(msg)

def rejects(exc, fun, *args, **kw):
    try:
        fun(*args, **kw)
    except exc:
        return
    raise RuntimeError("accepted invalid argument")

def jpeg(img):
    data = bytes(memoryview(img))
    n = data.find(b'\xff\xc0')
    check(data[:2] == b'\xff\xd8' and data[-2:] == b'\xff\xd9' and n > 0, "JPEG")
    check(data[n+5:n+9] == b'\x00\xf0\x01\x40', "dimensions")
    check(len(data) == img.size(), "size")
    return hashlib.sha256(data).digest()

def test():
    sensor.shutdown()
    for _ in range(2):
        check(sensor.reset() is None, "reset")
    print("PASS reset")
    first = sensor.snapshot()
    check((first.width(), first.height(), first.format()) == (320, 240, sensor.JPEG), "metadata")
    digest = jpeg(first)
    for i in range(5):
        jpeg(sensor.snapshot())
    gc.collect()
    check(jpeg(first) == digest, "stale image")
    print("PASS snapshot")
    rejects(ValueError, sensor.set_pixformat, -1)
    rejects(ValueError, sensor.set_framesize, -1)
    for fmt, bpp in ((sensor.GRAYSCALE,1), (sensor.RGB565,2), (sensor.JPEG,0)):
        sensor.set_pixformat(fmt)
        for fs, w, h in ((sensor.QQVGA,160,120), (sensor.QVGA,320,240)):
            sensor.set_framesize(fs)
            img = sensor.snapshot()
            check((img.width(),img.height(),img.format()) == (w,h,fmt), "mode")
            if bpp:
                check(img.size() == w*h*bpp, "raw bytes")
            else:
                check(bytes(memoryview(img)[:2]) == b'\xff\xd8', "jpeg header")
            print("PASS format", fmt, w, h, img.size())
    check(jpeg(first)==digest, "reconfigured image")
    sensor.shutdown()
    check(jpeg(first)==digest, "deinit image")

try:
    test()
finally:
    sensor.shutdown()
