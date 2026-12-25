import image,math
a=image.Image(40,30,image.GRAYSCALE)
a.draw_rectangle(1,2,5,9,150,fill=True).draw_rectangle(8,2,6,7,220,fill=True)
t=[(140,160),(210,255)]
b=a.find_blobs(t,x_stride=1)
assert len(b)==2 and b[0].rect()==(1,2,5,9) and b[0].pixels()==45
assert (b[0].cx(),b[0].cy())==(3,6) and b[0].density()==1 and b[0].code()==1
assert abs(abs(b[0].rotation())-math.pi/2)<.001 and 0<b[0].roundness()<1
assert b[1].code()==2 and b[1][4]==42
assert len(a.find_blobs(t,roi=(0,0,7,15)))==1
assert not a.find_blobs(t,pixels_threshold=50)
assert not a.find_blobs(t,area_threshold=50)
assert len(a.find_blobs(t,merge=True,margin=2))==2
c=a.find_blobs(t,merge=True,margin=3)[0]
assert c.count()==2 and c.code()==3 and c.pixels()==87 and c.rect()==(1,2,13,9)
assert a.find_blobs([(0,0)],invert=True,y_stride=2)[0].pixels()==45
r=image.Image(40,30,image.RGB565)
r.draw_rectangle(0,0,10,10,(255,0,0),fill=True).draw_rectangle(20,0,8,10,(0,255,0),fill=True)
b=r.find_blobs([(40,70,60,90,50,90),(75,100,-110,-60,60,100)])
assert len(b)==2 and b[0].pixels()==100 and b[1].code()==2
print("PASS P5 connectivity, moments, thresholds, ROI, strides, merge and LAB")
