import image, sensor, time, gc
try:
    sensor.reset()
    sensor.set_pixformat(sensor.RGB565)
    sensor.set_framesize(sensor.QQVGA)
    for fast in (False,True):
        sensor.set_fast_mode(fast)
        for i in range(30):
            sensor.snapshot().to_grayscale(x_scale=0.5)
        dt=[0]*300
        gc.collect()
        low=before=gc.mem_free()
        start=time.ticks_us()
        for i in range(300):
            t=time.ticks_us()
            f=sensor.snapshot()
            assert f.size()==38400 and f.width()==160 and f.height()==120
            f.to_grayscale(x_scale=0.5)
            dt[i]=time.ticks_diff(time.ticks_us(),t)
            assert f.width()==80 and f.height()==60 and f.size()==4800
            low=min(low,gc.mem_free())
        us=time.ticks_diff(time.ticks_us(),start)
        dt.sort()
        gc.collect()
        print("fast, fps, median/p95 us, free/low/free, mean",fast,300000000/us,dt[149],dt[284],before,low,gc.mem_free(),sum(memoryview(f))//f.size())
    print('PASS 600 live RGB565 to gray 80x60')
finally:
    sensor.shutdown()
