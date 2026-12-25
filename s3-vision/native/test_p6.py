"""Independent host references for the combined image firmware."""
import unittest
from pathlib import Path
from lab_table import lab
from PIL import Image, ImageFilter, ImageOps
from statistics import pstdev
import math

class Samples(unittest.TestCase):
    def test_lab(self):
        self.assertEqual([lab(x) for x in (0,65535,63488,2016,31)],
            [(0,0,0),(100,0,0),(53,80,67),(88,-86,83),(32,79,-108)])
        for p in range(65536):
            L,a,b=lab(p)
            self.assertTrue(0<=L<=100 and -128<=a<=127 and -128<=b<=127)
    def test_moments(self):
        pts=[(x,y) for y in range(2,11) for x in range(1,6)]
        self.assertEqual(len(pts),45)
        x,y=zip(*pts)
        self.assertEqual((sum(x)/45,sum(y)/45),(3,6))
        self.assertGreater(pstdev(y),pstdev(x))
        self.assertEqual(pstdev([0,0,200,200]),100)
        self.assertEqual(max(range(255),key=lambda t:(t+1)*(255-t)),127)
    def test_filters(self):
        a=Image.new('L',(9,9))
        a.putpixel((4,4),255)
        self.assertEqual(a.filter(ImageFilter.BoxBlur(1)).getpixel((4,4)),28)
        self.assertEqual(a.filter(ImageFilter.MedianFilter(3)).getpixel((4,4)),0)
        self.assertEqual(sum(a.filter(ImageFilter.MaxFilter(3)).tobytes()),9*255)
        self.assertEqual(a.filter(ImageFilter.SMOOTH).size,(9,9))
        self.assertEqual(a.filter(ImageFilter.Kernel((3,3),[1,2,1,2,4,2,1,2,1],16)).getpixel((4,4)),64)
        a.putpixel((7,4),200)
        self.assertEqual(a.rotate(-90).getpixel((4,7)),200)
    def test_scripts(self):
        root=Path(__file__).resolve().parent
        for f in list((root/'tests').glob('p[3456]*.py'))+list((root.parent/'examples_p6').glob('*.py')):
            compile(f.read_text(encoding='utf8'),str(f),'exec')

if __name__=='__main__':
    unittest.main()
