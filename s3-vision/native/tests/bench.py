# No image transfer. Collect a sample every frame and report only timing and memory.
import sensor, esp32, gc, time

def mem():
    gc.collect()
    return (gc.mem_free(), sum(r[1] for r in esp32.idf_heap_info(1<<11)),
            sum(r[1] for r in esp32.idf_heap_info(1<<10)))

def run(fmt, fs):
    sensor.set_pixformat(fmt)
    sensor.set_framesize(fs)
    samples = [0] * 300
    for _ in range(30):
        sensor.snapshot()
    before = mem()
    low = before[0]
    t0 = time.ticks_us()
    for i in range(300):
        t = time.ticks_us()
        img = sensor.snapshot()
        samples[i] = time.ticks_diff(time.ticks_us(), t)
        low = min(low, gc.mem_free())
    duration = time.ticks_diff(time.ticks_us(), t0)
    del img
    after = mem()
    samples.sort()
    print("fmt,fs",fmt,fs,"us",duration,"fps",300000000/duration,"median,p95", (samples[149]+samples[150])/2,samples[284],"mem",before,after,"low",low)

try:
    sensor.reset()
    for fmt,fs in ((sensor.JPEG,sensor.QVGA),(sensor.GRAYSCALE,sensor.QQVGA),(sensor.RGB565,sensor.QQVGA)):
        run(fmt,fs)
finally:
    sensor.shutdown()
