# 呼吸灯。GPIO21 经 1 kΩ 电阻接 LED 长脚，短脚接 GND。
# 先断开舵机。占空比 0 为灭，65535 为最亮。
from machine import Pin, PWM
import time

pin = Pin(21, Pin.OUT, value=0)
light = PWM(pin, freq=1000, duty_u16=0)
try:
    while True:
        for step in range(200):
            percent = 100 - abs(100 - step)
            light.duty_u16(percent * 65535 // 100)
            if step % 50 == 0:
                print("LED %", percent)
            time.sleep_ms(10)
finally:
    light.deinit()
    pin.init(Pin.IN)
