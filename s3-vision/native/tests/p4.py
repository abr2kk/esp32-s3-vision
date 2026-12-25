import image
def img(data):
    return image.Image(len(data),1,image.GRAYSCALE,buffer=bytes(data))
a=img([0,0,200,200])
h=a.get_histogram()
s=h.get_statistics()
assert h.bins()[200]==.5 and h.get_percentile(.75).value()==200
assert h.get_threshold().value()==0
assert s.mean()==100 and s.stdev()==100 and s.min()==0 and s.max()==200
assert a.get_statistics(roi=(1,0,1,1)).mean()==0
assert img(range(256)).get_histogram().get_threshold().value()==127
assert a.get_statistics([(100,255)]).mean()==200
assert bytes(a.binary([(190,220)],copy=True).invert())==bytes([255,255,0,0])
assert bytes(a)==bytes([0,0,200,200])
b=img([1,2,100,50])
for op,want in [('difference',[1,2,100,150]),('add',[1,2,255,250]),('sub',[0,0,100,150]),('b_and',[0,0,64,0]),('b_or',[1,2,236,250]),('b_xor',[1,2,172,250])]:
    assert bytes(getattr(a.copy(),op)(b))==bytes(want),op
assert abs(a.get_similarity(a).mean()-1)<.0001 and a.get_similarity(b).mean()<1
red=image.Image(3,3,image.RGB565).draw_rectangle(0,0,3,3,(255,0,0),fill=True)
s=red.get_statistics()
assert 52<=s.l_mean()<=54 and 79<=s.a_mean()<=81 and 66<=s.b_mean()<=68
assert red.get_histogram().get_percentile(.5).l_value()==s.l_mean()
assert red.binary([(40,70,60,90,50,90)]).get_pixel(0,0)==(255,255,255)
print("PASS P4 stats, histogram, Otsu, LAB, arithmetic and SSIM")
