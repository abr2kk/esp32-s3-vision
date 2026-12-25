import image, os
a=image.Image(20,20,image.GRAYSCALE)
assert a.draw_line((-4,1,4,1),50) is a
assert bytes(a)[20:26]==bytes([50]*5+[0])
a.draw_rectangle(2,2,7,6,90,2)
assert a.get_pixel(3,3)==90 and a.get_pixel(5,5)==0
a.draw_circle(5,5,2,30,fill=True)
assert a.get_pixel(5,5)==30 and a.get_pixel(7,5)==30
a.draw_ellipse(12,12,4,2,90,60,fill=True)
assert a.get_pixel(12,16)==60 and a.get_pixel(15,12)==0
a.draw_cross((1,18),80,size=2).draw_arrow(18,0,18,8,120)
assert a.get_pixel(0,18)==80 and a.get_pixel(18,8)==120
b=image.Image(20,20,image.RGB565)
b.draw_string(0,0,'A1',(255,0,0))
assert sum(bytes(b))>0
b.draw_image(a,2,2,roi=(2,2,5,5),alpha=255)
assert b.get_pixel(5,5)[0] in range(24,34)
a.draw_image(a,1,0)
assert a.get_pixel(6,5)==30
path='p3_tmp.pgm'
assert path not in os.listdir()
try:
    a.save(path)
    with open(path,'rb') as file:
        assert file.read().endswith(bytes(a))
finally:
    if path in os.listdir():os.remove(path)
print("PASS P3 eight drawing operations and PGM")
