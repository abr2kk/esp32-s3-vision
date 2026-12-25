import image
a=image.Image(9,9,image.GRAYSCALE).set_pixel(4,4,255)
def center(i):return i.get_pixel(4,4)
assert center(a.copy().mean(1))==28
assert center(a.copy().median(1))==0
assert center(a.copy().gaussian(1))==64
assert center(a.copy().bilateral(1))>=250
assert center(a.copy().laplacian(1))==255
assert center(a.copy().morph(1,[0,0,0,0,1,0,0,0,0]))==255
assert center(a.copy().erode(1))==0
assert sum(bytes(a.copy().dilate(1)))==255*9
assert center(a.copy().open(1))==0 and center(a.copy().close(1))==255
assert bytes(a.copy().top_hat(1))==bytes(a)
assert bytes(a.copy().invert().black_hat(1))==bytes(a)
g=image.Image(16,16,image.GRAYSCALE,buffer=bytes(range(256)))
assert bytes(g.copy().gamma_corr())==bytes(g)
assert g.copy().gamma_corr(2).get_pixel(0,4)>100
assert bytes(g.copy().histeq())==bytes(g)
assert bytes(g.copy().rotation_corr())==bytes(g)
assert bytes(g.copy().lens_corr(0))==bytes(g)
grid=a.copy().set_pixel(7,4,200)
assert grid.copy().rotation_corr(z_rotation=90).get_pixel(4,7)==200
assert grid.copy().rotation_corr(x_translation=1).get_pixel(8,4)==200
assert center(grid.copy().lens_corr())==255
for op in ['mean','median','gaussian','bilateral','laplacian','erode','dilate','open','close','top_hat','black_hat']:
    c=grid.to_rgb565(copy=True)
    assert getattr(c,op)(1) is c
    assert c.size()==162
for shape in ((1,1),(1,7),(17,1),(16,13)):
    w,h=shape
    p=image.Image(w,h,image.GRAYSCALE,buffer=bytes((i*67)%256 for i in range(w*h)))
    m=image.Image(w,h,image.GRAYSCALE).invert()
    for op in ('mean','gaussian','erode','dilate','open','close','top_hat','black_hat'):
        assert bytes(getattr(p.copy(),op)(1))==bytes(getattr(p.copy(),op)(1,mask=m)),op
for fn in [lambda:a.mean(-1),lambda:a.morph(1,[1]),lambda:a.gamma_corr(0),lambda:a.rotation_corr(zoom=0),lambda:a.find_blobs([(0,255)],x_stride=0),lambda:a.get_histogram(bins=1),lambda:a.draw_line(0,0,1,1,thickness=-1)]:
    try:fn()
    except (TypeError,ValueError):continue
    raise AssertionError('argument')
print("PASS P6 impulse, gradient, morphology, geometry, RGB565 and errors")
