"""Keep Windows cmd.exe commands short. Run upstream MicroPython QSTR tools."""
from pathlib import Path
import re
import runpy
import subprocess
import sys

mode, compiler, folder, *extra = sys.argv[1:]
folder = Path(folder)
flags = (folder / "cpp.flags").read_text(encoding="utf-8").splitlines()
rsp = folder / "cpp.rsp"
rsp.write_text("".join('"' + f.replace("\\", "\\\\").replace('"', '\\"') + '"\n'
                       for f in flags if f), encoding="utf-8")
pp = [compiler, "-E", "@" + rsp.as_posix()]
if mode == "pp":
    sources = (folder / "cpp.sources").read_text(encoding="utf-8").splitlines()
    sys.argv = [extra[0], "pp", *pp, "output", str(folder / "qstr.i.last"),
                "cflags", "-DNO_QSTR", "cxxflags", "-DNO_QSTR", "sources", *sources]
    runpy.run_path(extra[0], run_name="__main__")
elif mode == "header":
    target, *headers = extra
    source = b"\n".join(Path(name).read_bytes().replace(b"\r\n", b"\n") for name in headers)
    source = re.sub(rb"^Q\(.*\)", rb'"\g<0>"', source, flags=re.M)
    output = subprocess.check_output([*pp, "-"], input=source).replace(b"\r\n", b"\n")
    Path(target).write_bytes(re.sub(rb'^"(Q\(.*\))"', rb"\1", output, flags=re.M))
else:
    raise ValueError(mode)
