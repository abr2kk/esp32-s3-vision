# LED 闪烁。GPIO21 经 1 kΩ 电阻接 LED 长脚，短脚接 GND。
# 先断开舵机等其他外设。按 Shift+F5 停止并熄灯。
from machine import Pin
import time

led = Pin(21, Pin.OUT, value=0)
try:
    while True:
        led.on()
        print("LED ON")
        time.sleep_ms(500)
        led.off()
        print("LED OFF")
        time.sleep_ms(500)
finally:
    led.off()
    led.init(Pin.IN)
