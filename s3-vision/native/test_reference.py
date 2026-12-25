"""Detect gaps when sensor.c exports more public names."""
import re
import unittest
from pathlib import Path

root = Path(__file__).resolve().parent
src = (root / "sensor.c").read_text(encoding="utf8")
doc = (root.parent / "docs/API参考.md").read_text(encoding="utf8")

class ReferenceTest(unittest.TestCase):
    def test_sensor(self):
        entries = src.split(" sensor_globals[] = {")[1].split("};")[0]
        names = set(re.findall(r"FN\((\w+)\)", entries))
        extra = set(re.findall(r"MP_ROM_QSTR\(MP_QSTR_(\w+)\)", entries))
        names.update(extra - {"__name__","sensor"})
        self.assertGreater(len(names), 35)
        for name in sorted(names):
            with self.subTest(name=name):
                self.assertRegex(doc, r"\b" + name + (r"\b" if name.isupper() else r"\("))

    def test_image(self):
        entries = (root/"vision_image.c").read_text(encoding="utf8").split(" image_methods[] = {")[1].split("};")[0]
        for name in re.findall(r"MP_ROM_QSTR\(MP_QSTR_(\w+)\)", entries):
            self.assertIn("img." + name + "(",doc)

    def test_examples(self):
        for path in (root.parent / "examples_p1").glob("*.py"):
            self.assertIn(path.name,doc)
        for path in [*(root.parent / "examples_p2").glob("*.py"), *(root.parent / "examples_p6").glob("*.py")]:
            self.assertIn(path.name,doc)
            compile(path.read_text(encoding="utf8"),str(path),"exec")
        for example in re.findall(r"```python\n(.*?)```",doc,re.S):
            compile(example,"reference","exec")

if __name__ == "__main__":
    unittest.main()
