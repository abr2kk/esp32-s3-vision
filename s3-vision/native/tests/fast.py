import sensor, gc, time
def check(ok):
    if not ok:
        raise RuntimeError("fast grayscale")
try:
    sensor.reset()
    try:
        sensor.set_fast_grayscale(True)
        raise RuntimeError("JPEG accepted")
    except ValueError:
        pass
    sensor.set_pixformat(sensor.GRAYSCALE)
    sensor.set_framesize(sensor.QQVGA)
    sensor.set_fast_grayscale(True)
    sensor.set_colorbar(True)
    sensor.skip_frames(12)
    ref = bytes(memoryview(sensor.snapshot()))
    check(len(ref)==19200 and len(set(ref))>=8)
    for i in range(10):
        check(bytes(memoryview(sensor.snapshot()))==ref)
    sensor.set_colorbar(False)
    sensor.skip_frames(30)
    samples = [0]*300
    gc.collect()
    before = low = gc.mem_free()
    start = time.ticks_us()
    for i in range(300):
        t=time.ticks_us()
        img=sensor.snapshot()
        samples[i]=time.ticks_diff(time.ticks_us(),t)
        check(img.size()==19200 and img.width()==160 and img.height()==120)
        low=min(low,gc.mem_free())
    us=time.ticks_diff(time.ticks_us(),start)
    print("sample gray",sum(memoryview(img))/19200)
    del img
    gc.collect()
    after=gc.mem_free()
    samples.sort()
    print("fast us fps median p95 memory", us,300000000/us,(samples[149]+samples[150])/2,samples[284],before,low,after)
    check(sensor.__read_reg(0x380e)*256+sensor.__read_reg(0x380f)==416)
    sensor.set_fast_grayscale(False)
    sensor.skip_frames(6)
    check(sensor.__read_reg(0x380e)*256+sensor.__read_reg(0x380f)>416)
    check(sensor.snapshot().size()==19200)
    print("PASS fast and restore")
finally:
    sensor.shutdown()
