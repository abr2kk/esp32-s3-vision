# 创建空白图像 · Image
# 无需摄像头。创建灰度画布，画一个亮度阶梯。
import image

img = image.Image(160, 120, image.GRAYSCALE)
for i in range(8):
    img.draw_rectangle(i * 20, 0, 20, 120, color=i * 36, fill=True)
img.show()
