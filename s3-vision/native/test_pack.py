"""Offline checks of the actual build and intentionally damaged copies."""
import hashlib
import json
import unittest

from pack import BUILD, OUT, SIZE, verify_image, verify_table


class FactoryImage(unittest.TestCase):
    def test_merge(self):
        image = OUT / "s3-vision-p6-16MiB.bin"
        data = image.read_bytes()
        self.assertEqual(len(data), SIZE)
        self.assertEqual(hashlib.sha256(data).hexdigest(), image.with_suffix(".sha256").read_text().split()[0])
        entries = json.loads((BUILD / "flasher_args.json").read_text())["flash_files"]
        used = 0
        for address, name in sorted((int(k, 0), v) for k, v in entries.items()):
            binary = (BUILD / name).read_bytes()
            self.assertGreaterEqual(address, used)
            self.assertEqual(data[used:address], b"\xff" * (address - used))
            used = address + len(binary)
            self.assertEqual(data[address:used], binary)
        self.assertLessEqual(used, 0x800000)
        self.assertEqual(data[used:], b"\xff" * (SIZE - used))

    def test_bad_table(self):
        table = (BUILD / "partition_table/partition-table.bin").read_bytes()
        verify_table(table)
        for index in (32, 64 + 3, 96 + 4, 128, 144, 160):
            with self.subTest(index=index), self.assertRaises(ValueError):
                faulty = bytearray(table)
                faulty[index] ^= 1
                verify_table(faulty)

    def test_bad_application(self):
        app = (BUILD / "micropython.bin").read_bytes()
        verify_image(app, 0x7f0000)
        with self.assertRaises(ValueError):
            verify_image(app, len(app)-1)
        with self.assertRaises(ValueError):
            verify_image(app[:-1], 0x7f0000)
        for index in (0, 12, 23, 144, -1):
            with self.subTest(index=index), self.assertRaises(ValueError):
                faulty = bytearray(app)
                faulty[index] ^= 1
                verify_image(faulty, 0x7f0000)


if __name__ == "__main__":
    unittest.main()
