# 读取色块属性 · blob_geometry
# 用已知角度的椭圆测试质心、方向和形状。终端显示测量值。
import image

img = image.Image(160, 120, image.GRAYSCALE)
img.draw_ellipse(80, 60, 36, 16, 30, color=255, fill=True)
b = img.find_blobs([(200, 255)])[0]
print("x y w h", b.x(), b.y(), b.w(), b.h())
print("pixels area density", b.pixels(), b.area(), b.density())
print("center", b.cxf(), b.cyf())
print("rotation rad deg", b.rotation(), b.rotation_rad(), b.rotation_deg())
print("roundness elongation", b.roundness(), b.elongation())
print("code count", b.code(), b.count())
img.draw_rectangle(b.rect(), color=128)
img.draw_cross(b.cx(), b.cy(), color=0)
img.show()
