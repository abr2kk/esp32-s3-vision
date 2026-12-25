import io,time,sys
from pathlib import Path
from PIL import Image
from link import Link,ports
root=Path(__file__).resolve().parent
s=Link(ports()[0])
try:
    print(s.connect(),flush=True)
    s.reset()
    s.upload('sensor.py',(root/'board/sensor.py').read_bytes(),True)
    for path in sorted((root/('examples_p1' if s.native else 'examples')).glob('*.py')):
        s.reset()
        s.program(path.read_text(encoding='utf8'))
        t0=time.monotonic()
        count=overlays=0
        for item in s.receive():
            if time.monotonic()-t0>12:raise TimeoutError(path)
            if item[0]!='frame':continue
            _,(fmt,w,h,n,marks),b=item
            if fmt=='J':
                im=Image.open(io.BytesIO(b))
                im.load()
                assert im.size==(w,h)
            else:assert n==w*h*(2 if fmt=='R' else 1)
            count+=1
            overlays+=len(marks)
            if count==1:t1=time.monotonic()
            elif time.monotonic()-t1>float(sys.argv[1] if len(sys.argv)>1 else 2):break
        print(path.name,fmt,w,h,count,round((count-1)/(time.monotonic()-t1),2),'fps',overlays,'marks',flush=True)
        s.stop()
finally:
    s.close()
