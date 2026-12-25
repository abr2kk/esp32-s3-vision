# UART1 回环。先移除其他接线，用一根跳线连接 GPIO1 (TX) 和 GPIO2 (RX)。
# 115200、8N1。收到相同字节时打印 PASS。测试完移除跳线。
from machine import Pin, UART

port = UART(1, baudrate=115200, tx=Pin(1), rx=Pin(2), timeout=200, timeout_char=20)
try:
    data = b"S3 Vision"
    port.write(data)
    received = port.read(len(data))
    print("TX", data, "RX", received)
    print("PASS" if received == data else "Check GPIO1 -> GPIO2")
finally:
    port.deinit()
    Pin(1, Pin.IN)
    Pin(2, Pin.IN)
