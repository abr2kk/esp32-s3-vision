"""Check the actual Qt actions and compare script calls to the firmware export table."""
import ast
import os
import re
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
from studio import Studio, ROOT, STYLE
from example_catalog import GROUPS


def check_orientation(source):
    calls = sorted((node.lineno, node.func.attr, node.args) for node in ast.walk(ast.parse(source))
                   if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                   and isinstance(node.func.value, ast.Name) and node.func.value.id == "sensor")
    if not calls:
        return False
    names = [call[1] for call in calls]
    for control in ("set_hmirror", "set_vflip"):
        assert names.count(control) == 1
        index = names.index(control)
        assert names.index("reset") < index < names.index("skip_frames") < names.index("snapshot")
        assert ast.literal_eval(calls[index][2][0]) is False
    return True


def check():
    app = QApplication.instance() or QApplication([])
    app.setStyleSheet(STYLE)
    window = Studio(False)
    scripts = {}
    sensor_calls = set()
    try:
        actions = window.example_menu.actions()
        assert [a.text() for a in actions] == [g for g, _ in GROUPS]
        for top, (_, entries) in zip(actions, GROUPS):
            menu = top.menu()
            assert [(a.text(), a.data()) for a in menu.actions()] == entries
            for action in menu.actions():
                path = ROOT / action.data()
                assert path not in scripts, path
                source = path.read_text(encoding="utf8")
                compile(source, str(path), "exec")
                action.trigger()
                assert window.name == path.name and window.path is None, path
                assert window.edit.toPlainText().strip() == source.strip(), path
                calls = [c.func for c in ast.walk(ast.parse(source))
                         if isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute)]
                scripts[path] = {c.attr for c in calls}
                sensor_calls.update(c.attr for c in calls
                                    if isinstance(c.value, ast.Name) and c.value.id == "sensor")
        hardware = {p for p in scripts if p.parent.name == "hardware"}
        assert {p.stem for p in hardware} == {
            "led", "button", "irq", "pwm", "servo", "adc", "uart", "i2c", "spi", "blob_led"
        }
        for path in scripts:
            uses_camera = path.name not in {"Image.py", "blob_geometry.py"} and (
                path not in hardware or path.stem == "blob_led")
            assert check_orientation(path.read_text(encoding="utf8")) == uses_camera, path
        window.new_btn.click()
        template = (ROOT / "templates/new.py").read_text(encoding="utf8")
        assert window.name == "untitled.py" and window.path is None
        assert window.edit.toPlainText() == template
        assert check_orientation(template)
        compile(template, "untitled.py", "exec")
        window.edit.insertPlainText("# modified")
        original = window.edit.toPlainText()
        with patch.object(window, "confirm", return_value=False) as confirm:
            actions[0].menu().actions()[0].trigger()
            confirm.assert_called_once()
            window.new_btn.click()
            assert confirm.call_count == 2
            assert window.edit.toPlainText() == original
    finally:
        window.edit.document().setModified(False)
        window.close()
        window.worker.wait(5000)
    assert set((ROOT / "examples_api").glob("*/*.py")).issubset(scripts)
    firmware = (ROOT / "native/vision_image.c").read_text(encoding="utf8")
    exports = firmware.split(" image_methods[] = {")[1].split("};")[0]
    methods = set(re.findall(r"MP_QSTR_(\w+)", exports))
    assert len(methods) >= 51
    for name in methods:
        matches = [p for p, calls in scripts.items() if p.stem == name and name in calls]
        assert len(matches) == 1, (name, matches)
    native = ROOT / "native"
    sensor = (native / "sensor.c").read_text(encoding="utf8")
    public = set(re.findall(r"FN\((\w+)\)", sensor)) - {"name"}
    assert public and not public - sensor_calls, public - sensor_calls
    results = set()
    for header in ("vision_stats.h", "vision_blobs.h"):
        source = (native / header).read_text(encoding="utf8")
        results.update(re.findall(r"MP_QSTR_([a-z]\w*)", source))
    demonstrated = set().union(*(calls for p, calls in scripts.items()
                                 if p.parent.name in ("stats", "blobs")))
    assert results and not results - demonstrated, results - demonstrated
    index = (ROOT / "docs/示例索引.md").read_text(encoding="utf8")
    assert all(f"](../{p.relative_to(ROOT).as_posix()})" in index for p in scripts)
    print(f"PASS {len(actions)} groups, {len(scripts)} actions, {len(methods)} Image methods,"
          f" {len(public)} sensor functions, {len(results)} result methods")


if __name__ == "__main__":
    check()
