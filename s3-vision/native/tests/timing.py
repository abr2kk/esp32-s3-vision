import sensor, time, camera
print("sensor",dir(sensor))
print("camera",dir(camera),dir(camera.Camera))
r = sensor.__read_reg

def check(cond, msg):
    if not cond:
        raise RuntimeError(msg)

def invalid(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise RuntimeError("expected ValueError")

def exposure(us, expected):
    sensor.set_auto_exposure(False, exposure_us=us)
    sensor.skip_frames(5)
    actual = sensor.get_exposure_us()
    print("exposure",us,actual)
    check(abs(actual-expected) <= 24 and r(0x3503)&1, "exposure")

def rate(fps):
    sensor.set_framerate(fps)
    sensor.skip_frames(6)
    limit = sensor.get_framerate()
    count = 3 if fps == 1 else (300 if not fps or fps >= 60 else 45)
    start = time.ticks_us()
    for i in range(count):
        sensor.snapshot()
    actual = count*1000000/time.ticks_diff(time.ticks_us(), start)
    print("rate",fps,limit,actual, "AEC",sensor.get_exposure_us())
    # Check the actual timing registers independently of JPEG encoding,
    # framebuffer drops and garbage collection. Both JPEG profiles use 50 MHz.
    hts = (r(0x380c)<<8) | r(0x380d)
    vts = (r(0x380e)<<8) | r(0x380f)
    check(abs(50000000/(hts*vts)-limit)<0.01, "register rate")
    check(actual <= limit*1.02, "over limit")
    if actual < limit*0.92:
        print("WARN throughput under 92% of timing limit",actual,limit)
    if fps and fps<140:
        check(fps*0.99 < limit <= fps, "cap")

try:
    sensor.reset()
    print("Image",dir(sensor.snapshot()))
    invalid(sensor.set_auto_exposure,True,1000)
    invalid(sensor.set_auto_exposure,False,0)
    invalid(sensor.set_framerate,-1)
    # Hold JPEG complexity fixed when measuring frame-period programming.
    sensor.set_colorbar(True)
    rate(15)
    exposure(3000,3000)
    sensor.set_framesize(sensor.QQVGA)
    sensor.set_fast_mode(True)
    check(sensor.get_fast_mode(), "fast")
    sensor.skip_frames(6)
    check(abs(sensor.get_exposure_us()-3000)<12, "persist")
    rate(60)
    exposure(1,26)
    exposure(30000,16588)
    rate(0)
    check(r(0x380c)*256+r(0x380d) == 1300, "QQVGA line length")
    check(r(0x380e)*256+r(0x380f) == 416, "QQVGA frame length")
    check(sensor.get_exposure_us() == 10712, "clip")
    sensor.set_auto_exposure(True)
    rate(1)
    rate(999)
    rate(None)
    check(not (r(0x3503)&1), "auto")
    sensor.set_pixformat(sensor.GRAYSCALE)
    check(not sensor.get_fast_mode(), "restore")
    exposure(5000,5000)
    sensor.reset()
    check(not (r(0x3503)&1) and sensor.get_framerate()>27, "reset")
    print("PASS timing")
finally:
    sensor.shutdown()
