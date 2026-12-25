import time, gc, sensor

sensor.reset()
sensor._stream(False)
r = sensor.__read_reg
def pair(addr):
    return r(addr)*256+r(addr+1)
for fast in ([False, True] if hasattr(sensor, "set_fast_mode") else [False]):
    for name in ("JPEG", "GRAYSCALE", "RGB565"):
        sensor.set_pixformat(getattr(sensor, name))
        for size in ("QQVGA", "QVGA", "VGA"):
            sensor.set_framesize(getattr(sensor, size))
            if hasattr(sensor, "set_fast_mode"):
                sensor.set_fast_mode(fast)
            sensor.skip_frames(30)
            n = 300
            samples = [0]*n
            gc.collect()
            low = before = gc.mem_free()
            start = time.ticks_us()
            for i in range(n):
                tick = time.ticks_us()
                img = sensor.snapshot()
                samples[i] = time.ticks_diff(time.ticks_us(), tick)
                low = min(low,gc.mem_free())
                assert img.width() == sensor.width() and img.height() == sensor.height()
            dt = time.ticks_diff(time.ticks_us(), start)
            samples.sort()
            print(fast, name, size, round(n*1000000/dt, 2), "fps", img.size(), pair(0x380c), pair(0x380e), ((r(0x3500)&15)*65536+pair(0x3501))//16, pair(0x3a02), pair(0x3a14), r(0x3a00))
            del img
            gc.collect()
            print(dt,(samples[149]+samples[150])/2,samples[284],before,low,gc.mem_free())
sensor.shutdown()
