# Run after a soft reset. Measure retained heap outside the inner function.
import gc, image

def cycle():
    for i in range(20):
        a=image.Image(80,60,image.RGB565)
        a.set_pixel(1,2,65535)
        view=memoryview(a)
        a.to_grayscale()
        a.compress()
        a.to_rgb565()
        assert view[322]==255 and view[323]==255 and a.size()==9600

cycle()
samples=[0]*10
for i in range(10):
    cycle()
    gc.collect()
    samples[i]=gc.mem_free()
print("free after 10 batches",samples)
assert max(samples)-min(samples)<32768
print("PASS 200 image lifecycle cycles")
