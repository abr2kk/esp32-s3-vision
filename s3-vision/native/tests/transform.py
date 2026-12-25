import image, sensor, gc, time
G,R=image.GRAYSCALE,image.RGB565
def raw(img):
    return bytes(memoryview(img))
def bad(fn,**kwargs):
    try:
        fn(**kwargs)
    except (ValueError, TypeError):
        return
    raise RuntimeError("bad input not rejected")

a=image.Image(4,3,G,buffer=bytes(range(12)))
b=a.copy(roi=(1,1,3,2))
assert raw(b)==bytes([5,6,7,9,10,11])
b.set_pixel(0,0,200)
assert a.get_pixel(1,1)==5
assert raw(a.copy(roi=(-2,-1,4,3)))==bytes([0,1,4,5])
assert raw(a.copy(-1,1))==bytes([3,2,1,0,7,6,5,4,11,10,9,8])
bad(a.copy,roi=(4,0,1,1))
bad(a.copy,roi=(1,1,2147483647,-1))
bad(a.copy,x_scale=0)
bad(a.copy,x_scale=float('nan'))
bad(a.copy,x_scale=1e30)
print("PASS copy")
d=a.resize(2,3)
assert d is a and raw(d)==bytes([1,3,5,7,9,11])
assert raw(d.resize(4,3,copy=True))==bytes([1,1,3,3,5,5,7,7,9,9,11,11])
assert raw(d.scale(2,1,copy=True))==raw(d.resize(4,3,copy=True))
assert raw(d.crop(roi=(0,1,1,2),copy=True))==bytes([5,9])
bad(a.resize,width=0,height=1)
bad(a.resize,width=2000,height=2000)
for sx in range(1,13):
    original=image.Image(sx,1,G,buffer=bytes(range(sx)))
    for out in range(1,14):
        expected=bytes([(2*i+1)*sx//(2*out) for i in range(out)])
        assert raw(original.resize(out,1,copy=True))==expected
print("PASS resize scale crop")
colors=bytes([248,0,7,224,0,31,255,255])
c=image.Image(4,1,R,buffer=colors)
old=memoryview(c)
gray=c.to_grayscale(copy=True)
assert raw(c)==colors and raw(gray)==bytes([76,149,28,255])
assert raw(c.to_grayscale(rgb_channel=1,copy=True))==bytes([0,255,0,255])
assert c.to_grayscale() is c
gc.collect()
assert raw(c)==raw(gray) and bytes(old)==colors
print("PASS to_grayscale")
assert gray.to_rgb565() is gray and gray.format()==R
assert raw(gray)==bytes([74,105,148,178,24,227,255,255])
assert c.to_rgb565(copy=True).get_pixel(3,0)==(255,255,255)
print("PASS to_rgb565")
try:
    sensor.reset()
    sensor.set_pixformat(R)
    sensor.set_framesize(sensor.QQVGA)
    sensor.set_fast_mode(True)
    sensor.skip_frames(15)
    f=sensor.snapshot()
    assert f.copy(roi=(11,7,33,16)).get_pixel(2,2)==f.get_pixel(13,9)
    for name,op in (('copy',f.copy), ('resize',lambda:f.resize(80,60,copy=True)), ('to_grayscale',lambda:f.to_grayscale(copy=True)), ('to_rgb565',lambda:c160.to_rgb565(copy=True))):
        c160=f.to_grayscale(copy=True)
        for i in range(30): op()
        dt=[0]*300
        gc.collect()
        low=before=gc.mem_free()
        for i in range(300):
            t=time.ticks_us()
            op()
            dt[i]=time.ticks_diff(time.ticks_us(),t)
            low=min(low,gc.mem_free())
        dt.sort()
        gc.collect()
        print(name,"median/p95 us, free/low/free",dt[149],dt[284],before,low,gc.mem_free())
    sensor.set_pixformat(image.JPEG)
    photo=sensor.snapshot()
    assert raw(photo.copy())==raw(photo)
    bad(photo.resize,width=10,height=10)
    decoded=photo.to_rgb565(copy=True)
    assert decoded.format()==R and decoded.size()==38400
    assert raw(photo.to_grayscale(roi=(4,3,100,50)))==raw(decoded.to_grayscale(roi=(4,3,100,50)))
    print("PASS transform and JPEG decode")
finally:
    sensor.shutdown()
