import gc, image
G=image.GRAYSCALE
C=image.RGB565
def row(p):
    return image.Image(len(p),1,G,buffer=bytes(p))
def check():
    g=row([0,50,100,200])
    mask=row([0,0,255,0])
    assert bytes(g.copy().add(30,mask=mask))==bytes([0,50,130,200])
    assert bytes(g.binary([(90,120)],zero=True,copy=True))==bytes([0,50,0,200])
    assert g.get_statistics(difference=g).max()==0
    assert g.get_histogram(bins=2).bins()==[.75,.25]
    assert abs(g.get_similarity(g,dssim=True).mean())<.001
    assert g.get_statistics([(250,255)]).max()==0
    assert bytes(g.copy().mean(1,threshold=True))==bytes([0,0,0,255])
    assert bytes(row([0,255,0]).dilate(1,threshold=0))==bytes([255]*3)
    assert bytes(row([0,0,255]).erode(1,threshold=2))==bytes([0,0,0])
    assert bytes(row([10,20,30]).histeq())==bytes([0,128,255])
    assert bytes(row([0,1,2]).draw_image(row([20,30,40]),-1,0,alpha=128))==bytes([15,21,2])
    assert row([10]).draw_line(x0=0,y0=0,x1=1,y1=1,color=100).get_pixel(0,0)==100
    p=image.Image(5,4,C).draw_rectangle(0,0,5,4,(255,0,0),fill=True)
    assert p.copy().add((0,255,0)).get_pixel(2,1)==(255,255,0)
    assert p.copy().sub((0,255,0)).get_pixel(2,1)==(255,0,0)
    assert p.get_histogram().get_threshold().a_value()==80
    assert row([0]).draw_image(p,roi=(0,0,1,1),rgb_channel=0).get_pixel(0,0)==255
    assert p.rotation_corr(x_rotation=15,y_rotation=-12).size()==40
    for fn in [lambda:g.add(p),lambda:g.mean(1,mask=p),lambda:g.get_similarity(row([1])),
               lambda:g.binary([(0,255)],to_bitmap=True),lambda:p.find_blobs([(0,100)]),
               lambda:g.get_statistics(roi=(9,9,1,1)),lambda:g.draw_circle(0,0,-1),
               lambda:g.copy().compress().mean(1)]:
        try:fn()
        except (TypeError,ValueError):continue
        raise AssertionError('error handling')
    f=image.Image(640,480,C)
    f.draw_rectangle(0,0,640,480,(0,255,0),fill=True)
    b=f.find_blobs([(75,100,-110,-60,60,100)])[0]
    assert b.rect()==(0,0,640,480) and b.pixels()==307200
    assert abs(b.cxf()-319.5)<.01 and abs(b.cyf()-239.5)<.01
    assert .55<b.roundness()<.58
    print('PASS VGA blob',b.rect(),b.pixels(),b.roundness())
check()
print('PASS masks, bounds and errors')
