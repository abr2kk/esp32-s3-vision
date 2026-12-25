# Execute multiple times with a raw REPL soft reset between runs.
import sensor, gc
if sensor.get_windowing() != (0,0,320,240):
    raise RuntimeError("stale sensor state")
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_windowing(100,80)
gc.collect()
if sensor.snapshot().size() != 8000:
    raise RuntimeError("invalid cropped frame")
print("PASS fresh state")
# Deliberately do not shut down. Verify the camera guard on the next reset.
