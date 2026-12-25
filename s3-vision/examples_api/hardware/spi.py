# SPI 回环。先移除其他接线，用一根跳线连接 GPIO1 (MOSI) 和 GPIO2 (MISO)。
# GPIO21 输出时钟，保持悬空。无需片选或从机，测试完移除跳线。
from machine import Pin, SPI

spi = SPI(1, baudrate=500000, polarity=0, phase=0,
          sck=Pin(21), mosi=Pin(1), miso=Pin(2))
try:
    data = bytes([0x55, 0xAA, 0x00, 0xFF])
    received = bytearray(len(data))
    spi.write_readinto(data, received)
    print("TX", list(data), "RX", list(received))
    print("PASS" if bytes(received) == data else "Check GPIO1 -> GPIO2")
finally:
    spi.deinit()
    Pin(1, Pin.IN)
    Pin(2, Pin.IN)
    Pin(21, Pin.IN)
