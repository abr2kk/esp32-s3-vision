import image, os
prefix='p2check_'
if any(n.startswith(prefix) for n in os.listdir()):
    raise RuntimeError('test filename in use')
def read(path):
    with open(path,'rb') as f:
        return f.read()
try:
    c=image.Image(4,2,image.RGB565,buffer=b'\xf8\x00\x07\xe0\x00\x1f\xff\xff'*2)
    g=c.to_grayscale(copy=True)
    path=prefix+'gray.pgm'
    assert g.save(path) is g
    assert read(path)==b'P5\n4 2\n255\n'+bytes([76,149,28,255])*2
    path=prefix+'rgb.ppm'
    c.save(path,roi=(1,0,2,2))
    assert read(path)==b'P6\n2 2\n255\n'+bytes([0,255,0,0,0,255])*2
    path=prefix+'photo.jpg'
    original=bytes(memoryview(c))
    c.save(path,quality=80)
    assert read(path)==bytes(memoryview(c.compress(quality=80,copy=True)))
    assert bytes(memoryview(c))==original
    j=c.compress()
    j.save(path)
    assert read(path)==bytes(memoryview(j))
    for name in ('bad.bmp','bad.pgm','bad.ppm'):
        try:
            j.save(prefix+name)
            raise RuntimeError('invalid format accepted')
        except ValueError:
            assert prefix+name not in os.listdir()
    try:
        j.save(prefix+'missing/file.jpg')
        raise RuntimeError('invalid path accepted')
    except OSError:
        pass
    print('PASS save P5 P6 JPEG ROI and errors')
finally:
    for name in ('gray.pgm','rgb.ppm','photo.jpg','bad.bmp','bad.pgm','bad.ppm'):
        if prefix+name in os.listdir():
            os.remove(prefix+name)
