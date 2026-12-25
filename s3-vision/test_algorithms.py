"""Deterministic test vectors. Run on the PC or via the Studio editor."""
import sys
if sys.implementation.name != 'micropython':
    import types, struct
    from pathlib import Path
    from functools import wraps
    def viper(fn):
        @wraps(fn)
        def native(*args):
            if fn.__name__ == '_hist':
                args = (args[0], memoryview(args[1]).cast('I')) + args[2:]
            return fn(*args)
        return native
    sys.modules['micropython'] = types.SimpleNamespace(viper=viper)
    sys.modules['camera'] = types.SimpleNamespace(Camera=None,GrabMode=None,
        PixelFormat=types.SimpleNamespace(JPEG=1,GRAYSCALE=2,RGB565=3),
        FrameSize=types.SimpleNamespace(QQVGA=4,QVGA=5,VGA=6))
    sensor = types.ModuleType('sensor')
    sensor.ptr8 = sensor.ptr32 = int
    exec((Path(__file__).parent/'board'/'sensor.py').read_text(encoding='utf8'),vars(sensor))
else:
    import sensor

def image(data,w=5,h=5,fmt=sensor.GRAYSCALE):
    sensor._last = sensor.Image(bytes(data),w,h,fmt)
    return sensor._last

def reject(fn):
    try: fn()
    except ValueError: return
    raise AssertionError('Expected ValueError')

impulse = [0]*25
impulse[12] = 255
square = [255 if 0<x<4 and 0<y<4 else 0 for y in range(5) for x in range(5)]
assert image(impulse).gaussian().data == bytes([0]*5+[0,16,32,16,0,0,32,64,32,0,0,16,32,16,0]+[0]*5)
assert image(impulse).mean().get_pixel(2,2)==28
assert image(impulse).dilate().data==bytes(square)
assert image(square).erode().data==bytes(impulse)
assert image(impulse).opening().data==bytes(25)
assert image(impulse).closing().data==bytes(impulse)
assert image(impulse).difference(bytes(square)).data==bytes([a^b for a,b in zip(impulse,square)])
edge = [20,20,220,220,220]*5
img = image(edge)
assert img.get_threshold()==20
assert img.get_histogram((0,1,2,3))[20]==6
stats = img.get_statistics((1,1,2,3))
assert stats['min']==20 and stats['max']==220 and stats['mean']==120 and stats['stdev']==100
assert img.find_edges().data==bytes(5)+bytes([0,200,200,0,0])*3+bytes(5)
assert image(edge).find_edges(201).data==bytes(25)
assert image(edge).binary().data==bytes([0,0,255,255,255]*5)
assert image(edge).binary([(20,20)],invert=True).data==bytes([0,0,255,255,255]*5)
assert image(edge).histeq().data==bytes([0,0,255,255,255]*5)
assert image([255]*25).binary().data==bytes(25)
assert image([44]*25).histeq().data==bytes([44]*25)
assert image([248,0,7,224,0,31,255,255],4,1,sensor.RGB565).to_grayscale().data==bytes([77,149,29,255])
reject(lambda: image(impulse).get_histogram((4,3,2,2)))
reject(lambda: image(impulse).difference(b'short'))
reject(lambda: image(impulse).erode(-1))
reject(lambda: image(impulse).binary([(-1,127)]))
reject(lambda: image([],5,5,sensor.JPEG).gaussian())
reject(lambda: img.mean())
sensor._last = None
print('Vision tests OK')
