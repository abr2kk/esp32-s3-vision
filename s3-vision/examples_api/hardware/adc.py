# 10 kΩ 电位器两端接 3V3 和 GND，滑动端接 GPIO1。不要接 5 V。
# 输出 16 位归一化读数，量程边缘可能饱和。按 Shift+F5 停止。
from machine import Pin, ADC
import time

adc = ADC(Pin(1), atten=ADC.ATTN_11DB)
while True:
    total = 0
    for i in range(16):
        total += adc.read_u16()
    print("ADC", total // 16)
    time.sleep_ms(200)
