"""Measure the 160x120 grayscale filter script over USB. No flash file writes."""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from link import Link, ports

def bench(link, count, radius, output, fast):
    link.reset()
    link.program(f"""import time, sensor, gc
sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_fast_mode({fast})
sensor.skip_frames(15)
n={count}
out={output}
radius={radius}
if not out: sensor._stream(False)
t=time.ticks_us
diff=time.ticks_diff
tot=[0,0,0]
for i in range(n+3):
    if i==3:
        gc.collect()
        begin=t()
    a=t()
    img=sensor.snapshot()
    b=t()
    if radius: img.gaussian(radius)
    c=t()
    if out==1: img.show()
    if out==2: img.compress(quality=80).show()
    d=t()
    if i>=3:
        tot[0]+=diff(b,a)
        tot[1]+=diff(c,b)
        tot[2]+=diff(d,c)
print('fps', round(n*1000000/diff(t(),begin),2),'mean ms capture/filter/send',[round(v/(1000*n),3) for v in tot])
""")
    start=time.monotonic()
    frames=0
    for pkt in link.receive():
        if time.monotonic()-start>100:raise TimeoutError()
        if pkt[0]=='text':print(pkt[1].strip(),end=' ')
        if pkt[0]=='frame':
            assert pkt[1][:3]==['J' if output==2 else 'G',160,120]
            frames+=1
    assert frames==(count+3 if output else 0)
    print('r',radius,'output',output,'fast',fast,'frames',frames,flush=True)

if __name__=='__main__':
    l=Link(ports()[0])
    try:
        print(l.connect())
        count=int(sys.argv[1]) if len(sys.argv)>1 else 15
        for r,out,fast in [(0,1,False),(3,1,False),(3,0,True),(3,2,True)]:
            bench(l,count,r,out,fast)
        l.s.write(b'\x02')
    finally:l.close()
