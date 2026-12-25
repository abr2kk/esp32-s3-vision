"""Native USB test of the QQVGA JPEG color path using sensor-generated bars."""
from io import BytesIO
from PIL import Image
from usb_rates import Link, ports

def run(link,fast):
    link.reset()
    link.program(f"""
import sensor
sensor.reset()
sensor.set_pixformat(sensor.JPEG)
sensor.set_framesize(sensor.QQVGA)
sensor.set_fast_mode({fast})
sensor.set_framerate(30)
sensor.set_quality(82)
sensor.set_auto_whitebal(False)
sensor.set_auto_gain(False)
sensor.set_auto_exposure(False)
sensor.set_colorbar(True)
sensor.skip_frames(24)
for i in range(30):
    sensor.snapshot().show()
""")
    count=0
    for message in link.receive():
        if message[0]!='frame':
            continue
        _,meta,data=message
        assert meta[:3]==['J',160,120]
        with Image.open(BytesIO(data)) as frame:
            assert frame.size==(160,120)
            pixels=[frame.getpixel((x,60)) for x in range(10,160,20)]
            if not count:
                print('fast',fast,'JPEG bars',pixels,flush=True)
            masks=[(r>=128)*4+(g>=128)*2+(b>=128) for r,g,b in pixels]
            assert masks==[7,6,3,2,5,4,1,0],masks
        count+=1
    assert count==30
    print("PASS 30 QQVGA JPEG bar frames",flush=True)

if __name__=='__main__':
    link=Link(ports()[0])
    try:
        print(link.connect(),link.machine)
        for fast in (False,True):
            run(link,fast)
        link.s.write(b'\x02')
    finally:
        link.close()
