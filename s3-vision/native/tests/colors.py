import image
a=image.Image(1,1,image.RGB565)
for i in range(65536):
    a.set_pixel(0,0,i)
    a.set_pixel(0,0,a.get_pixel(0,0))
    assert a.get_pixel(0,0,False)==i
g=image.Image(1,1,image.GRAYSCALE)
for i in range(256):
    assert g.set_pixel(0,0,(i,i,i)).get_pixel(0,0)==i
print('PASS 65536 RGB565 and 256 gray')
