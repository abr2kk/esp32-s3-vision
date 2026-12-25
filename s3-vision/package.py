from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from example_catalog import GROUPS
base=Path("dist/S3VisionP6_4")
scripts=[Path(rel) for _,group in GROUPS for _,rel in group]+[Path("templates/new.py")]
for p in scripts:
    assert p.read_bytes()==(base/'_internal'/p).read_bytes(),p
for kind in ('Examples','Windows'):
    items=scripts+[Path("example_catalog.py"),Path("docs/示例索引.md"),Path("docs/API参考.md")]
    if kind=="Windows":
        items += [Path("Start.cmd")]+[p for p in base.rglob("*") if p.is_file()]
    target=Path(str(base)+"-"+kind+".zip")
    with ZipFile(target,"w",ZIP_DEFLATED,compresslevel=4) as z:
        if kind == 'Windows':
            for f in Path('../licenses/studio').rglob('*'):
                if f.is_file():
                    z.write(f,Path('licenses')/f.relative_to('../licenses/studio'))
        for p in items:
            z.write(p)
    with ZipFile(target) as z:
        assert z.testzip() is None
        assert len(z.namelist()) == len(set(z.namelist())) >= len(items)
        print(target,len(items),target.stat().st_size)
