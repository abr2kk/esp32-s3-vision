"""Generate the RGB565 -> CIE L*a*b* table in flash from sRGB, D65."""
from pathlib import Path

def linear(x):
    x /= 255
    return x / 12.92 if x <= .04045 else ((x + .055) / 1.055)**2.4

def cie(x):
    return x**(1/3) if x > (6/29)**3 else x * (29/6)**2 / 3 + 4/29

def lab(p):
    r,g,b = p>>11, (p>>5)&63, p&31
    r,g,b = linear((r<<3)|(r>>2)),linear((g<<2)|(g>>4)),linear((b<<3)|(b>>2))
    x = cie((.4124564*r+.3575761*g+.1804375*b)/.95047)
    y = cie(.2126729*r+.7151522*g+.072175*b)
    z = cie((.0193339*r+.119192*g+.9503041*b)/1.08883)
    return round(116*y-16),round(500*(x-y)),round(200*(y-z))

if __name__ == '__main__':
    target = Path(__file__).parent/'work'/'lab.inc'
    text = ''.join('{%d,%d,%d},\n'%lab(p) for p in range(65536))
    if not target.exists() or target.read_text()!=text:
        target.write_text(text,encoding='ascii')
