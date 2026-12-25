"""Exercise hardware scripts with simulated peripherals. Never opens the USB port."""
import sys
from pathlib import Path
from unittest.mock import Mock, patch, call

HERE = Path(__file__).resolve().parent / "examples_api" / "hardware"


def run(name, setup=None, ticks=()):
    hw, camera, clock, output = Mock(), Mock(), Mock(), Mock()
    pin = hw.Pin.return_value
    clock.sleep_ms.side_effect = [*ticks, KeyboardInterrupt]
    if setup:
        setup(hw, camera)
    path = HERE / (name + ".py")
    with patch.dict(sys.modules, machine=hw, sensor=camera, time=clock):
        try:
            exec(compile(path.read_bytes(), str(path), "exec"), {"print": output})
        except KeyboardInterrupt:
            assert name in ("button", "irq", "pwm", "led", "adc", "blob_led")
    assert all(c.args[0] in (1, 2, 21) for c in hw.Pin.call_args_list)
    return hw, pin, output


def check():
    hw, pin, out = run("led", ticks=[None])
    pin.on.assert_called_once()
    pin.off.assert_called()
    pin.init.assert_called_with(hw.Pin.IN)

    def key(hw, camera):
        hw.Pin.return_value.value.side_effect = [1, 1, 0, 0]
    _, _, out = run("button", key, [None] * 3)
    assert out.call_args_list == [call("RELEASED", 1), call("PRESSED", 0)]

    def interrupt(hw, camera):
        pin = hw.Pin.return_value
        pin.irq.side_effect = lambda handler, **kw: handler(pin) if handler else None
        pin.value.side_effect = [0, 0, 1]
    _, pin, out = run("irq", interrupt, [None] * 3)
    out.assert_called_with("count", 1)
    pin.irq.assert_called_with(handler=None)

    hw, _, _ = run("pwm", ticks=[None] * 200)
    pwm = hw.PWM.return_value
    assert [c.args[0] for c in pwm.duty_u16.call_args_list[::100]] == [0, 65535, 0]
    pwm.deinit.assert_called_once()
    hw, _, _ = run("servo", ticks=[None] * 5)
    pwm = hw.PWM.return_value
    assert [c.args[0] for c in pwm.duty_ns.call_args_list] == [
        1500000, 1400000, 1500000, 1600000, 1500000]
    pwm.deinit.assert_called_once()

    def adc(hw, camera):
        hw.ADC.return_value.read_u16.side_effect = range(16)
    _, _, out = run("adc", adc)
    out.assert_called_once_with("ADC", 7)

    def buses(hw, camera):
        uart = hw.UART.return_value
        uart.read.side_effect = lambda n: uart.write.call_args.args[0][:n]
        hw.SPI.return_value.write_readinto.side_effect = lambda tx, rx: rx.__init__(tx)
        hw.I2C.return_value.scan.return_value = [60]
    for name in ("spi", "uart"):
        hw, _, out = run(name, buses)
        out.assert_called_with("PASS")
        getattr(hw, name.upper()).return_value.deinit.assert_called_once()
    hw, _, out = run("i2c", buses)
    hw.I2C.assert_called_once_with(0, sda=hw.Pin.return_value, scl=hw.Pin.return_value, freq=100000)
    out.assert_called_once_with("I2C", ["0x3c"])

    def scene(hw, camera):
        frame = Mock()
        camera.snapshot.side_effect = [frame, frame, KeyboardInterrupt]
        frame.find_blobs.side_effect = [[], [Mock()]]
    hw, pin, _ = run("blob_led", scene)
    assert pin.value.call_args_list == [call(False), call(True)]
    pin.off.assert_called_once()
    pin.init.assert_called_with(hw.Pin.IN)
    print("PASS 10 hardware scripts (simulated)")


if __name__ == "__main__":
    check()
