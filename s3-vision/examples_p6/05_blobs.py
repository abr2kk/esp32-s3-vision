# LAB 阈值依次对应红、绿、蓝。实物受光照影响，按目标区域的统计值调整。
import sensor
sensor.reset()
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
# sensor.set_colorbar(True)  # 没有彩色物体时可用彩条检查
sensor.skip_frames(20)
thresholds = [(25,70,35,110,10,105), (65,100,-120,-35,20,115), (8,36,10,110,-128,-45)]
while True:
    img = sensor.snapshot()
    for b in img.find_blobs(thresholds, area_threshold=80, pixels_threshold=60):
        img.draw_rectangle(b.rect(), color=(255,255,255))
        img.draw_cross(b.cx(), b.cy(), color=(255,255,0))
        img.draw_string(b.x(), b.y(), str(b.code()))
    img.show()
