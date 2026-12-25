"""Validate ESP-IDF artifacts and build an offline, blank-data factory image."""
import hashlib
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "work/b"
OUT = ROOT / "out"
SIZE = 0x1000000
PARTITIONS = [
    ("nvs", 1, 2, 0x9000, 0x6000),
    ("phy_init", 1, 1, 0xF000, 0x1000),
    ("mpy", 0, 0, 0x10000, 0x7F0000),
    ("vfs", 1, 0x81, 0x800000, 0x800000),
]


def require(test, message):
    if not test:
        raise ValueError(message)


def verify_table(table):
    require(len(table) == 0xC00, "partition table size")
    for i, expected in enumerate(PARTITIONS):
        magic, typ, sub, start, size, label, flags = struct.unpack_from("<HBBII16sI", table, i*32)
        actual = (label.rstrip(b"\0").decode("ascii"), typ, sub, start, size)
        require(magic == 0x50AA and not flags and actual == expected, f"partition {i}: {actual}")
    end = 32 * len(PARTITIONS)
    require(table[end:end+16] == b"\xeb\xeb" + b"\xff"*14, "unexpected partition")
    require(hashlib.md5(table[:end]).digest() == table[end+16:end+32], "partition MD5")
    require(table[end+32:] == b"\xff" * (len(table)-end-32), "extra partition data")


def verify_image(data, limit):
    require(56 < len(data) <= limit, "image does not fit")
    require(data[0] == 0xE9 and data[12:14] == b"\x09\x00", "wrong ESP32-S3 header")
    require(data[23] == 1 and hashlib.sha256(data[:-32]).digest() == data[-32:], "image digest")


def pack():
    info = json.loads((BUILD / "flasher_args.json").read_text())
    files = {int(k, 0): v for k, v in info["flash_files"].items()}
    require(files == {0: "bootloader/bootloader.bin", 0x8000: "partition_table/partition-table.bin",
                      0x10000: "micropython.bin"}, "unexpected flash layout")
    cfg = set((BUILD / "sdkconfig").read_text(encoding="utf-8").splitlines())
    for setting in ["ESPTOOLPY_FLASHSIZE_16MB=y", "SPIRAM_MODE_OCT=y", "SPIRAM=y",
                    "OV3660_SUPPORT=y", "ESP_DEFAULT_CPU_FREQ_MHZ=240"]:
        require("CONFIG_" + setting in cfg, setting)
    data = {offset: (BUILD / name).read_bytes() for offset, name in files.items()}
    verify_table(data[0x8000])
    verify_image(data[0], 0x8000)
    require(data[0][3] >> 4 == 4, "bootloader flash size")
    verify_image(data[0x10000], PARTITIONS[2][-1])
    elf = (BUILD / "micropython.elf").read_bytes()
    for symbol in (b"camera_module", b"esp_camera_init", b"ov3660_init", b"tud_cdc_n_read"):
        require(symbol + b"\0" in elf, f"missing {symbol}")
    merged = bytearray(b"\xff" * SIZE)
    for address, contents in data.items():
        merged[address:address + len(contents)] = contents
    OUT.mkdir(exist_ok=True)
    require(b"S3 Vision P6 N16R8" in elf and b"sensor_module\0" in elf and b"vision_image_module\0" in elf, "missing P6")
    app = OUT / "s3-vision-p6-app.bin"
    app.write_bytes(data[0x10000])
    require(app.read_bytes() == data[0x10000], "app readback mismatch")
    digest = hashlib.sha256(data[0x10000]).hexdigest()
    app.with_suffix(".sha256").write_text(f"{digest}  {app.name}\n", encoding="ascii")
    (OUT / "s3-vision-p6-partitions.bin").write_bytes(data[0x8000])
    dest = OUT / "s3-vision-p6-16MiB.bin"
    dest.write_bytes(merged)
    require(dest.read_bytes() == merged, "readback mismatch")
    checksum = hashlib.sha256(merged).hexdigest()
    dest.with_suffix(".sha256").write_text(f"{checksum}  {dest.name}\n", encoding="ascii")
    print(f"PASS: {len(data[0x10000])} app bytes, {len(merged)} flash bytes, SHA-256 {checksum}")


if __name__ == "__main__":
    pack()
