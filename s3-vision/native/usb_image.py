"""P2 USB regression. Only synthetic images are decoded by Pillow, nothing is saved."""
import io
from pathlib import Path
import sys
from time import monotonic
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from link import Link, ports

def run():
    link=Link(sys.argv[1] if len(sys.argv)>1 else ports()[0])
    try:
        print(link.connect(),link.machine)
        assert link.machine.startswith(('S3 Vision P2 ', 'S3 Vision P6 '))
        link.reset()
        link.program(r"""
import image
r=image.Image(32,16,image.RGB565,buffer=(b'\xf8\x00'*16+b'\x00\x1f'*16)*16)
r.show()
r.compress(copy=True,quality=95).show()
g=image.Image(17,13,image.GRAYSCALE,buffer=b'\x80'*221)
g.compress().show()
g.to_grayscale().show()
""")
        data=[v for v in link.receive() if v[0]=='frame']
        assert [v[1][:3] for v in data]==[['R',32,16],['J',32,16],['J',17,13],['G',17,13]]
        with Image.open(io.BytesIO(data[1][2])) as j:
            assert j.size==(32,16)
            for x,color in [(5,(255,0,0)),(25,(0,0,255))]:
                assert max(abs(c-e) for c,e in zip(j.getpixel((x,5)),color))<=16
        with Image.open(io.BytesIO(data[2][2])) as j:
            assert j.size==(17,13) and j.mode=='L'
            assert abs(j.getpixel((0,0))-128)<=2
        assert all(abs(c-128)<=6 for c in data[3][2])
        print('PASS USB RGB565, color JPEG, gray JPEG and gray decode')
        link.reset()
        demo=Path(__file__).resolve().parent.parent/'examples_p2'/'01_image.py'
        link.program(demo.read_text(encoding='utf8').replace('while True:', 'for _ in range(330):'))
        count=0
        for event in link.receive():
            if event[0]!='frame':
                continue
            _,meta,frame=event
            assert meta[:4]==['G',64,48,3072]
            assert frame[24*64+29:24*64+36]==b'\xff'*7
            count+=1
            if count==30:
                t=monotonic()
        assert count==330
        print("PASS demo, 300 USB frames, fps",round(300/(monotonic()-t),2))
        link.reset()
        print(link.execute('import image; print(image.Image(1,1,image.GRAYSCALE).size())'))
        link.s.write(b'\x02')
    finally:
        link.close()
if __name__=='__main__':
    run()
