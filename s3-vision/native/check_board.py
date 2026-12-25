"""P0.3 only. Run from the USB REPL after migration. No camera capture."""
import esp32
import os
import sys
import gc


def check(ok, label):
    if not ok:
        raise RuntimeError(label)


def main():
    print(os.uname(), sys.version)
    check(os.uname().machine.startswith(("S3 Vision P0 N16R8", "S3 Vision P1 N16R8", "S3 Vision P2 N16R8", "S3 Vision P6 N16R8")), "firmware")
    part = esp32.Partition
    apps = part.find(part.TYPE_APP)
    running = part(part.RUNNING).info()
    check(len(apps) == 1 and running[:5] == (0, 0, 0x10000, 0x7f0000, "mpy"), "app")
    data = part.find(part.TYPE_DATA, label="vfs")
    check(len(data) == 1 and data[0].info()[2:4] == (0x800000, 0x800000), "vfs")
    import camera
    check(hasattr(camera, "Camera"), "camera import")
    gc.collect()
    psram = sum(region[0] for region in esp32.idf_heap_info(1 << 10))
    print("PSRAM heap bytes", psram, "GC free", gc.mem_free())
    check(psram >= 7 * 1024 * 1024, "PSRAM")
    buf = bytearray(1024 * 1024)
    for pos in range(0, len(buf), 4096):
        buf[pos] = pos >> 12
    check(all(buf[p] == p >> 12 for p in range(0, len(buf), 4096)), "RAM readback")
    name = "_s3_p0_test.tmp"
    check(name not in os.listdir("/"), "test filename in use")
    payload = b"S3 Vision P0\n"
    with open("/" + name, "wb") as out:
        out.write(payload)
    try:
        with open("/" + name, "rb") as source:
            check(source.read() == payload, "file readback")
    finally:
        os.remove("/" + name)
    print("PASS P0.3 smoke", running, os.statvfs("/"))


main()
