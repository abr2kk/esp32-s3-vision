# 仅用于支持 50 Hz、1500 µs 中位、3.3 V 信号的位置舵机。
# 信号接 GPIO21，按舵机规格独立供电，电源负极与板子 GND 相连。
# 卸下负载并留出活动空间。运行后自动回中并停止输出脉冲。
from machine import Pin, PWM
import time

pin = Pin(21, Pin.OUT, value=0)
servo = PWM(pin, freq=50, duty_ns=1500000)
try:
    for pulse_us in (1500, 1400, 1500, 1600, 1500):
        print("pulse us", pulse_us)
        servo.duty_ns(pulse_us * 1000)
        time.sleep_ms(800)
finally:
    servo.deinit()
    pin.init(Pin.IN)
