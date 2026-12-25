import image, sensor, gc
G, R = image.GRAYSCALE, image.RGB565
assert (G, R, image.JPEG) == (sensor.GRAYSCALE, sensor.RGB565, sensor.JPEG)

def bad(fn, *a):
    try:
        fn(*a)
    except (ValueError, TypeError):
        return
    raise RuntimeError("invalid args accepted")

g = image.Image(3, height=2, pixformat=G)
assert (g.width(), g.height(), g.format(), g.size()) == (3, 2, G, 6)
assert bytes(memoryview(g)) == bytes(6)
for args in [(0,1,G), (1024,1024,G), (1,-1,R), (1,2,23)]:
    bad(image.Image, *args)
print("PASS Image and fields")
src = bytearray([248,0,7,224,0,31])
c = image.Image(3, 1, R, buffer=src)
src[0] = 0
assert [c.get_pixel(i,0) for i in range(3)] == [(255,0,0),(0,255,0),(0,0,255)]
assert c.get_pixel((0,0),False) == 63488
assert c.get_pixel(x=1,y=0,rgbtuple=False) == 2016
assert c.get_pixel(-1,0) is None and c.get_pixel(0,1) is None
print("PASS get_pixel")
assert g.set_pixel((2,1),123) is g and g.get_pixel((2,1),rgbtuple=True)==(123,)*3
assert g.set_pixel(x=0,y=0,pixel=(255,0,0)).get_pixel(0,0)==76
assert c.set_pixel(0,0,(0,0,255)).get_pixel(0,0,False)==31
assert c.set_pixel((0,0),pixel=65535).get_pixel(0,0)==(255,)*3
assert c.set_pixel(3,0,0) is c and c.size()==6
bad(g.set_pixel,0,0,256)
bad(c.set_pixel,0,0,(1,2,-1))
bad(c.get_pixel,(1,))
bad(g.set_pixel,1,0)
try:
    image.Image(3,2,G,buffer=b'a')
    raise RuntimeError('short buffer')
except ValueError:
    pass
buf=memoryview(c)
del c
gc.collect()
assert bytes(buf)==bytes([255,255,7,224,0,31])
print("PASS set_pixel and buffer")
try:
    sensor.reset()
    sensor.set_framesize(sensor.QQVGA)
    sensor.set_pixformat(R)
    a=sensor.snapshot()
    assert type(a) is image.Image
    a.set_pixel(0,0,(0,255,0))
    b=sensor.snapshot()
    assert a.get_pixel(0,0)==(0,255,0)
    sensor.set_pixformat(image.JPEG)
    j=sensor.snapshot()
    bad(j.get_pixel,0,0)
    bad(j.set_pixel,0,0,0)
    print("PASS camera pixels", b.get_pixel(80,60))
finally:
    sensor.shutdown()
