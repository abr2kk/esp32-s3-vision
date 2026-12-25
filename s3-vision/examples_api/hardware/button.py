# 按键两端接 GPIO1 和 GND。使用内部上拉，松开为 1，按下为 0。
# 只在状态改变时打印，按 Shift+F5 停止。
from machine import Pin
import time

key = Pin(1, Pin.IN, Pin.PULL_UP)
last = None
while True:
    level = key.value()
    if level != last:
        time.sleep_ms(20)  # 等待按键触点稳定
        if level == key.value():
            print("RELEASED" if level else "PRESSED", level)
            last = level
    time.sleep_ms(5)
