"""Offline Studio protocol, RGB order, JPEG and built-in sensor protection."""
import io
import os
import unittest
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PIL import Image
from PySide6.QtWidgets import QApplication
from widgets import Monitor
from link import Link

class HostTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_native_no_upload(self):
        link = Link.__new__(Link)
        link.native = True
        self.assertFalse(link.upload("sensor.py", b"raise Exception", True))

    def test_packets(self):
        class Source(io.BytesIO):
            in_waiting = 1
        link = Link.__new__(Link)
        link.buf = bytearray()
        link.s = Source(b'hello\r\n\x1eSV1["G",3,1,3,[]]\n\x04\x1e\n\x04\x04>')
        self.assertEqual(list(link.receive()), [('text','hello\n'), ('frame',['G',3,1,3,[]],b'\x04\x1e\n')])

    def test_render(self):
        m = Monitor()
        m.attach((['R',3,1,6,[]], bytes.fromhex('f80007e0001f')))
        self.assertEqual([m.raw.pixelColor(i,0).name() for i in range(3)], ['#ff0000','#00ff00','#0000ff'])
        m.attach((['G',3,1,3,[]], bytes((0,127,255))))
        self.assertEqual(m.raw.pixelColor(1,0).name(), '#7f7f7f')
        f = io.BytesIO()
        Image.new('RGB',(320,240),'white').save(f,format='JPEG')
        m.attach((['J',320,240,len(f.getvalue()),[]], f.getvalue()))
        self.assertEqual(m.raw.pixelColor(0,0).name(), '#ffffff')

if __name__ == '__main__':
    unittest.main()
