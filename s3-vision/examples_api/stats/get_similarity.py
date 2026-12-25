# 结构相似度 SSIM · get_similarity
# 对照原图与遮住中心区域的副本。越接近 1，结构越相似。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

img = sensor.snapshot()
reference = img.copy()
img.draw_rectangle(40, 30, 80, 60, color=255, fill=True)
s = img.get_similarity(reference)
print("SSIM mean stdev min max", s.mean(), s.stdev(), s.min(), s.max())
img.show()
