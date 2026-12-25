import image, sensor, time, gc
def check_jpeg(a):
    b=memoryview(a)
    assert a.format()==image.JPEG and len(b)==a.size()
    assert bytes(b[:2])==b'\xff\xd8' and bytes(b[-2:])==b'\xff\xd9'
def bad(a,q):
    try:
        a.compress(quality=q)
        raise RuntimeError('quality accepted')
    except ValueError:
        pass
def bars():
    row=b'\xf8\x00'*16+b'\x00\x1f'*16
    return image.Image(32,16,image.RGB565,buffer=row*16)
c=bars()
bad(c,0)
bad(c,101)
j=c.compress(quality=95,copy=True)
assert c.format()==image.RGB565
check_jpeg(j)
assert j.compress() is j
d=j.to_rgb565(copy=True)
print("red/blue",d.get_pixel(5,5),d.get_pixel(25,5))
for x,expected in ((5,(255,0,0)),(25,(0,0,255))):
    assert max(abs(v-e) for v,e in zip(d.get_pixel(x,5),expected))<=16
g=image.Image(17,13,image.GRAYSCALE,buffer=b'\x80'*221)
assert g.compress() is g
check_jpeg(g)
assert abs(g.to_grayscale().get_pixel(0,0)-128)<=6
# Exercise the overflow retry with high-frequency detail.
buf=bytearray(64*64*2)
seed=123
for i in range(len(buf)):
    seed=(seed*25173+13849)&65535
    buf[i]=seed>>8
detail=image.Image(64,64,image.RGB565,buffer=buf).compress(quality=100)
check_jpeg(detail)
assert detail.size()>1024+64*64//2
assert detail.to_rgb565().size()==8192
assert bytes(memoryview(j.compress(copy=True)))==bytes(memoryview(j))
print('PASS compress fixed and retry')
try:
    sensor.reset()
    sensor.set_pixformat(image.RGB565)
    sensor.set_framesize(sensor.QQVGA)
    sensor.skip_frames(10)
    f=sensor.snapshot()
finally:
    sensor.shutdown()
for i in range(30): f.compress(copy=True)
dt=[0]*300
gc.collect()
low=before=gc.mem_free()
for i in range(300):
    t=time.ticks_us()
    j=f.compress(copy=True)
    dt[i]=time.ticks_diff(time.ticks_us(),t)
    check_jpeg(j)
    low=min(low,gc.mem_free())
dt.sort()
gc.collect()
print("compress median/p95 us, free/low/free, bytes",dt[149],dt[284],before,low,gc.mem_free(),j.size())
print("PASS compress camera")
