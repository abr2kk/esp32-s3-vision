# 按键两端接 GPIO1 和 GND。下降沿触发，按住不重复计数。
# 回调只记录事件，在主循环中消抖、计数和打印。
from machine import Pin
import time

key = Pin(1, Pin.IN, Pin.PULL_UP)
pending = False
count = 0

def pressed(pin):
    global pending
    pending = True

print("Press GPIO1")
key.irq(trigger=Pin.IRQ_FALLING, handler=pressed)
try:
    while True:
        if pending:
            time.sleep_ms(20)
            if key.value() == 0:
                count += 1
                print("count", count)
                while key.value() == 0:
                    time.sleep_ms(5)
                time.sleep_ms(20)
            pending = False
        time.sleep_ms(5)
finally:
    key.irq(handler=None)
