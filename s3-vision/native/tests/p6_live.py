# Measure processing on the board, excluding USB rendering.
import sensor, image, gc, time
colors=[(25,70,35,110,10,105),(65,100,-120,-35,20,115),(8,36,10,110,-128,-45)]
gray=[(128,255)]

def measure(name,fn,num=300):
    for i in range(30):
        fn()
    dt=[0]*num
    gc.collect()
    low=before=gc.mem_free()
    t0=time.ticks_us()
    for i in range(num):
        t=time.ticks_us()
        fn()
        dt[i]=time.ticks_diff(time.ticks_us(),t)
        low=min(low,gc.mem_free())
    us=time.ticks_diff(time.ticks_us(),t0)
    dt.sort()
    gc.collect()
    print(name,num,round(num*1000000/us,2),dt[num//2-1],dt[num*95//100-1],before,low,gc.mem_free())

def detect():
    f=sensor.snapshot()
    objs=f.find_blobs(ranges,area_threshold=50,pixels_threshold=50,merge=True)
    for b in objs:
        x,y,w,h=b.rect()
        assert 0<=x<=b.cx()<x+w<=160 and 0<=y<=b.cy()<y+h<=120
        f.draw_rectangle(b.rect()).draw_cross(b.cx(),b.cy())

try:
    sensor.reset()
    sensor.set_pixformat(sensor.RGB565)
    sensor.set_framesize(sensor.QQVGA)
    sensor.set_colorbar(True)
    sensor.skip_frames(20)
    f=sensor.snapshot()
    found=f.find_blobs(colors,area_threshold=100,pixels_threshold=100)
    print('bar objects',[(b.rect(),b.code(),b.pixels()) for b in found[:8]])
    for x,code in ((70,2),(110,1),(130,4)):
        assert any(b.code()==code and b.x()<=x<b.x()+b.w() and b.h()>=110 for b in found)
    sensor.set_colorbar(False)
    g=f.to_grayscale(copy=True)
    print('name count fps median_us p95_us before low after')
    measure('P3 draw',lambda:g.draw_rectangle(0,0,160,120).draw_cross(80,60).draw_string(1,2,'S3 P6'))
    measure('P4 stats',lambda:g.get_statistics())
    measure('P5 LAB fixed',lambda:f.find_blobs(colors))
    measure('P6 mean',lambda:g.mean(1))
    measure('P6 gaussian',lambda:g.gaussian(1))
    measure('P6 open',lambda:g.open(1))
    for fmt in [sensor.GRAYSCALE,sensor.RGB565]:
        sensor.set_pixformat(fmt)
        sensor.set_fast_mode(True)
        sensor.skip_frames(30)
        ranges=gray if fmt==sensor.GRAYSCALE else colors
        sample=sensor.snapshot()
        print('format and scene means',fmt,sample.get_statistics()[0])
        if fmt==sensor.GRAYSCALE:
            measure('P4 binary live',lambda:sensor.snapshot().binary(gray))
        measure('P5 gray live' if fmt==sensor.GRAYSCALE else 'P5 LAB live',detect)
    print('PASS P3-P6 real frames')
finally:
    sensor.shutdown()
