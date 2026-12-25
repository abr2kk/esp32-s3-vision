# 先移除回环跳线。3.3 V 模块 SDA 接 GPIO1，SCL 接 GPIO2，接好电源和地。
# 若模块没有上拉电阻，两根信号线各经 4.7 kΩ 上拉到 3V3。
# 必须指定引脚，I2C(0) 的默认引脚 GPIO8、9 用于摄像头。
from machine import Pin, I2C

bus = I2C(0, sda=Pin(1), scl=Pin(2), freq=100000)
addresses = bus.scan()
print("I2C", [hex(addr) for addr in addresses])
if not addresses:
    print("No device. Check power, SDA, SCL and pull-ups.")
