import sensor, hashlib, gc
sensor.reset()
try:
    for mode in (False, True):
        for fmt in (sensor.GRAYSCALE, sensor.RGB565):
            sensor.set_pixformat(fmt)
            for fs in (sensor.QQVGA,sensor.QVGA,sensor.VGA):
                sensor.set_framesize(fs)
                sensor.set_fast_mode(mode)
                # Freeze automatic color and exposure before byte-for-byte comparisons.
                sensor.set_auto_whitebal(False)
                sensor.set_auto_gain(False)
                sensor.set_auto_exposure(False)
                sensor.set_colorbar(True)
                sensor.skip_frames(12)
                print("bars", mode, fmt, fs, sensor.get_framerate())
                ref = None
                for n in range(15):
                    buf = memoryview(sensor.snapshot())
                    digest = hashlib.sha256(buf).digest()
                    if ref is None:
                        ref = digest
                        print(len(buf),len(set(buf[:sensor.width()])))
                        if len(set(buf[:sensor.width()])) < 6:
                            raise RuntimeError("blank bars")
                    elif ref != digest:
                        raise RuntimeError("unstable bars")
                    del buf
                gc.collect()
    print("PASS bars")
finally:
    sensor.shutdown()
