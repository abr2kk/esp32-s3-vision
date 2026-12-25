import image,gc
G=image.GRAYSCALE
def cycle():
    g=image.Image(64,48,G)
    g.draw_rectangle(2,3,20,30,255,fill=True)
    h=g.get_histogram()
    assert h.get_threshold().value()==0
    assert g.find_blobs([(200,255)])[0].pixels()==600
    g.gaussian(1).open(1)
def batch():
    for j in range(20):cycle()
batch()
gc.collect()
batch()
gc.collect()
samples=[0]*30;used=[0]*30
for i in range(30):
    batch()
    gc.collect()
    samples[i]=gc.mem_free();used[i]=gc.mem_alloc()
print('free',samples,'allocated',used)


# ESP32 may resize its GC heap. Check retained allocations and available PSRAM.
assert max(used)-min(used)<2048
assert min(samples)>8000000
print('PASS 600 mixed cycles')
