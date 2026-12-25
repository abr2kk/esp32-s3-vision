import sensor, time, gc, hashlib

def check(value):
    if not value:
        raise RuntimeError("unexpected value")
def rejects(exc, fn, *a, **kw):
    try:
        fn(*a, **kw)
    except exc:
        return
    raise RuntimeError("expected exception")

def test():
    sensor.reset()
    rejects(ValueError, sensor.skip_frames, -1)
    rejects(ValueError, sensor.skip_frames, time=-1)
    for args, kw, minimum in [
            ((), {}, 300), ((), {'time':85}, 85), ((2,), {}, 0),
            ((100,), {'time':60}, 60), ((), {'n':0}, 0)]:
        t = time.ticks_ms()
        sensor.skip_frames(*args, **kw)
        dt = time.ticks_diff(time.ticks_ms(), t)
        print("skip", args, kw, dt)
        check(minimum <= dt < minimum + 550)
    print("PASS skip_frames")
    # Freeze automatic color and exposure before byte-for-byte comparisons.
    sensor.set_auto_whitebal(False)
    sensor.set_auto_gain(False)
    sensor.set_auto_exposure(False)
    sensor.set_colorbar(True)
    rejects(ValueError, sensor.set_quality, -1)
    rejects(ValueError, sensor.set_quality, 101)
    # OV3660 may still be transitioning to the test pattern. JPEG lengths
    # depend on the scene, so check the quantizer in the actual bitstream.
    sensor.skip_frames(20)
    sizes,steps = [],[]
    for q in (30, 90):
        sensor.set_quality(q)
        sensor.skip_frames(6)
        data=bytes(memoryview(sensor.snapshot()))
        pos=data.find(b'\xff\xdb')
        check(pos>=0 and data[pos+4]==0)
        sizes.append(len(data))
        steps.append(data[pos+5])
    print("JPEG sizes and luma DC steps",sizes,steps)
    check(steps==[45,7])
    print("PASS quality")
    rejects(NotImplementedError, sensor.set_windowing, (80,60))
    for fmt,bpp in ((sensor.RGB565,2),(sensor.GRAYSCALE,1)):
        sensor.set_pixformat(fmt)
        sensor.skip_frames(6)
        ref = bytes(memoryview(sensor.snapshot()))
        row = 120*320*bpp
        bars = [ref[row+x*bpp:row+(x+1)*bpp].hex() for x in range(20,320,40)]
        print("bars", fmt, bars)
        check(len(set(bars)) == 8)
        if bpp == 2:
            # White, yellow, cyan, green, magenta, red, blue, black.
            for bar, mask in zip(bars, (7,6,3,2,5,4,1,0)):
                pixel = int(bar,16)
                check(((pixel>>11)>=16) == bool(mask&4))
                check((((pixel>>5)&63)>=32) == bool(mask&2))
                check(((pixel&31)>=16) == bool(mask&1))
        else:
            check(bars == sorted(bars, reverse=True))
        for args, roi in [(((100,80),),(110,80,100,80)), ((-5,3,27,42),(0,3,22,42)),
                          (((17,11,57,47),),(17,11,57,47)), ((128,96),(96,72,128,96))]:
            sensor.set_windowing(*args)
            x,y,w,h = roi
            print("requested",args,"got",sensor.get_windowing())
            check(sensor.get_windowing() == roi)
            img = sensor.snapshot()
            check((img.width(),img.height(),img.size()) == (w,h,w*h*bpp))
            got = bytes(memoryview(img))
            expected = b''.join(ref[(i*320+x)*bpp:(i*320+x+w)*bpp] for i in range(y,y+h))
            diff = sum(a!=b for a,b in zip(got,expected))
            print("ROI", roi, diff)
            check(diff == 0)
        for args in [(0,0),(321,0,1,1),(1,2,3)]:
            rejects(ValueError, sensor.set_windowing, *args)
        sensor.set_framesize(sensor.QVGA)
        check(sensor.get_windowing() == (0,0,320,240))
        print("PASS window",fmt)
    sensor.set_colorbar(False)
    sensor.skip_frames(6)
    check(bytes(memoryview(sensor.snapshot())) != ref)
    print("PASS colorbar")
    view = memoryview(sensor.snapshot())
    digest = hashlib.sha256(view).digest()
    for _ in range(5):
        gc.collect()
        sensor.snapshot()
    check(hashlib.sha256(view).digest()==digest)
    print("PASS memoryview lifetime")
try:
    test()
finally:
    sensor.shutdown()
