# Compare to full 2D reference using a white mask. No camera is needed.
import image,gc,time
G=image.GRAYSCALE
for w,h in [(1,1),(1,9),(11,1),(2,2),(4,3),(17,13),(33,27)]:
    raw=bytes((i*67+i*i*11+(i>>2)*157)%256 for i in range(w*h))
    f=image.Image(w,h,G,buffer=raw)
    m=image.Image(w,h,G).invert()
    for name in ['mean','gaussian']:
        for r in range(1,6):
            a=getattr(f.copy(),name)(r)
            b=getattr(f.copy(),name)(r,mask=m)
            if bytes(a)!=bytes(b):
                assert r==5 and name=='gaussian'
                assert max(abs(x-y) for x,y in zip(bytes(a),bytes(b)))<=1
            assert bytes(f)==raw
            v=image.Image(w,h,G).invert()
            assert bytes(getattr(v,name)(r))==bytes(m)
print('PASS 70 filter comparisons, borders and constant white')
for w,h in [(160,120),(320,240)]:
    raw=bytes((i*67+(i>>3)*29)%256 for i in range(w*h))
    f=image.Image(w,h,G,buffer=raw)
    m=image.Image(w,h,G).invert()
    assert bytes(f.copy().gaussian(3))==bytes(f.copy().gaussian(3,mask=m))
    print('PASS exact gaussian(3)',w,h)
    for name in ['mean','gaussian']:
        for r in ([1,2,3,4,5] if w==160 else [3]):
            op=getattr(f,name)
            for i in range(5):op(r)
            n=100 if w==160 else 30
            times=[0]*n
            gc.collect()
            t0=time.ticks_us()
            for i in range(n):
                t=time.ticks_us()
                op(r)
                times[i]=time.ticks_diff(time.ticks_us(),t)
            us=time.ticks_diff(time.ticks_us(),t0)
            times.sort()
            print(w,name,r,n,'median/p95 us',times[n//2-1],times[(95*n-1)//100],'fps',round(n*1000000/us,2))
print('PASS smooth')
