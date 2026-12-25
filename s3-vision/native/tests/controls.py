# OV3660 register readback is independent of the driver's status cache.
import sensor
reg = sensor.__read_reg

def check(ok, name):
    if not ok:
        raise RuntimeError(name)

def test():
    sensor.reset()
    sensor.set_pixformat(sensor.RGB565)
    sensor.set_framesize(sensor.QQVGA)
    sensor.skip_frames(time=400)
    check((reg(0x300a),reg(0x300b)) == (0x36,0x60), "PID")
    for name, address, mask, inverse in [
        ("auto_gain",0x3503,2,True), ("auto_exposure",0x3503,1,True),
        ("auto_whitebal",0x5001,1,False), ("hmirror",0x3821,6,False),
        ("vflip",0x3820,6,False), ("colorbar",0x503d,0xc0,False)]:
        fn = getattr(sensor,"set_"+name)
        for enable in (True,False,True):
            check(fn(enable=enable) is None, name)
            expected = (0x80 if name=="colorbar" else mask) if enable!=inverse else 0
            actual = reg(address)&mask
            print(name,enable,actual)
            check(actual==expected,name)
            if name in ("hmirror","vflip"):
                check(getattr(sensor,"get_"+name)() == enable,name)
            sensor.skip_frames(3)
            check(sensor.snapshot().size()==38400,name)
        print("PASS",name)
    sensor.set_colorbar(False)
    sensor.skip_frames(6)
    for fn, kw in [(sensor.set_auto_gain,{'gain_db':4}),
                   (sensor.set_auto_gain,{'gain_db_ceiling':6}),
                   (sensor.set_auto_whitebal,{'rgb_gain_db':(1,2,3)})]:
        try:
            fn(False,**kw)
        except NotImplementedError:
            continue
        raise RuntimeError("unsupported argument ignored")
    for name in ("brightness","contrast","saturation"):
        fn = getattr(sensor,"set_"+name)
        for k in (-4,4):
            try:
                fn(k)
            except ValueError:
                continue
            raise RuntimeError("invalid level")
        for v in (-3,-2,-1,0,1,2,3,0):
            check(fn(v) is None, name)
            if name=="brightness":
                check(reg(0x5587)==abs(v)*16 and reg(0x5588)&8==(8 if v<0 else 0),name)
            if name=="contrast":
                check(reg(0x5586)==(v+4)*8,name)
            if name=="saturation":
                check(reg(0x5385)==120+12*v,name)
            sensor.skip_frames(3)
            raw=memoryview(sensor.snapshot())
            check(len(raw)==38400,name)
            if v in (-3,0,3):
                print(name,v,"sample green",sum((raw[i]&7)*8+(raw[i+1]>>5) for i in range(0,38400,120)) / 320)
        print("PASS",name)
    sensor.set_brightness(-2)
    sensor.set_auto_gain(False)
    sensor.set_framesize(sensor.QVGA)
    sensor.snapshot()
    check(reg(0x3503)&2 and reg(0x5587)==32 and reg(0x5588)&8,"persistence")
    print("PASS reinit")
try:
    test()
finally:
    sensor.shutdown()
