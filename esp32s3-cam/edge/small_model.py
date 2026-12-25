"""Generate a shape-only conversion for exactly the pinned S3 YOLO11n INT8 graph."""
from pathlib import Path
from math import prod
import hashlib
import struct
import sys

components = Path(__file__).resolve().parents[1] / 'private' / 'components'
sys.path.insert(0, str(components / 'esp-dl' / 'spec'))
import fbs as fb

source = components / 'coco_detect/models/s3/coco_detect_yolo11n_320_s8_v1.espdl'
original = source.read_bytes()
if hashlib.sha256(original).hexdigest() != '69a2125826430a46dca7edeb9193324da12758be7bcfa34d862ce31f34152986':
    raise ValueError('Expected the original coco_detect 0.4.3 ESP32-S3 model')
buf = original[16:]
graph = fb._fb_indirect(buf, fb._fb_field(buf, fb._fb_root(buf), 18))
changes = {}
width = int(sys.argv[2])
height = {64:64, 96:96, 128:96, 160:128}[width]
rows, cols = height//32, width//32
tokens = rows * cols


def tables(parent, field):
    start, n = fb._fb_vec(buf, fb._fb_field(buf, parent, field))
    return [fb._fb_indirect(buf, start + 4*i) for i in range(n)]


def child(parent, field):
    return fb._fb_indirect(buf, fb._fb_field(buf, parent, field))


def change(pos, before, after):
    if before == after:
        return
    if fb._i64(buf, pos) != before or changes.setdefault(pos+16, (before, after)) != (before, after):
        raise ValueError('Overlapping or inconsistent shape fields')


# The S3 RHS packing transposes complete blocks of 16 columns only.
# Below 16, keep both slices nonempty by splitting after one column.
# Transposing this one-column block leaves the entire tail column-major.
def attention(dims):
    block = 1 if tokens < 16 else 16
    mapping = {100:tokens, 96:block, 6:1, 4:tokens-block}
    if len(dims) == 5:
        mapping[16] = block
    return [mapping.get(d,d) for d in dims]


def convert(dims):
    if not dims:
        return []
    b, h, w, c, *tail = dims
    if h == 2:
        return attention(dims)
    if h == w and h in (320,160,80,40,20,10):
        return [b, h*height//320, w*width//320, c]
    if dims == [1,128,10,10]:
        return [1,128,rows,cols]
    if h == c == 10 and w in (128,256):
        return [1,rows,w,cols]
    raise ValueError(dims)


for field in (12,14,16):
    for value in tables(graph,field):
        dims = fb._parse_fb_value_info(buf,value)['dims']
        if not dims:
            continue
        shape = child(child(child(value,6),6),6)
        for dim, old, new in zip(tables(shape,4), dims, convert(dims), strict=True):
            change(fb._fb_field(buf,child(dim,4),6),old,new)

nodes, _, _ = fb._parse_fb_graph(buf,graph)
shape_inputs = {name for node in nodes if node['op_type'] in ('Slice','Reshape') for name in node['inputs'][1:]}
modified = 0
for tensor in tables(graph,8):
    info = fb._parse_fb_tensor(buf,tensor)
    if info['name'] not in shape_inputs:
        continue
    if info['dtype'] != 7:
        raise ValueError(info['name'])
    dims = info['int_data']
    target = [-1,128,rows,cols] if dims == [-1,128,10,10] else attention(dims)
    if dims != target:
        data,_ = fb._fb_vec(buf,fb._fb_field(buf,tensor,14) or fb._fb_field(buf,tensor,20))
        for i,(old,new) in enumerate(zip(dims,target,strict=True)):
            change(data+8*i,old,new)
        modified += 1
if modified != 15:
    raise ValueError('Unexpected Slice/Reshape graph')

check = bytearray(original)
for offset, (_,new) in changes.items():
    struct.pack_into('<q',check,offset,new)
nodes, _, values = fb._parse_fb_graph(check[16:],graph)
for node in nodes:
    if node['op_type'] in ('Reshape','Transpose'):
        assert prod(values[node['inputs'][0]]['dims']) == prod(values[node['outputs'][0]]['dims'])
    if node['op_type'] == 'MatMul':
        a, b = (values[key]['dims'] for key in node['inputs'][:2])
        assert a[-1] == b[-2] and values[node['outputs'][0]]['dims'] == a[:-1] + b[-1:]
assert values['images']['dims'] == [1,height,width,3]
for i in range(3):
    for name, channels in [('box',64),('score',80)]:
        assert values[name+str(i)]['dims'] == [1,height>>(3+i),width>>(3+i),channels]
out = Path(sys.argv[1])
header = ('#pragma once\nstatic constexpr size_t modelBytes%d = %d;\n' % (width,len(original))
          + 'static constexpr ShapeEdit edits%d[] = {\n' % width
          + ''.join('    {%d,%d,%d},\n' % (pos,*values) for pos,values in sorted(changes.items()))
          + '};\n')
if not out.exists() or out.read_text() != header:
    out.write_text(header, encoding='ascii')
print(f'YOLO {width}x{height}: {modified} shape tensors, {len(changes)} dimensions, unchanged INT8 weights')
