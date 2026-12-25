"""Small OpenMV-style sensor API for the Freenove ESP32-S3 and OV3660."""
import camera, time, sys, json, micropython
from camera import Camera, PixelFormat, FrameSize, GrabMode

JPEG, GRAYSCALE, RGB565 = PixelFormat.JPEG, PixelFormat.GRAYSCALE, PixelFormat.RGB565
QQVGA, QVGA, VGA = FrameSize.QQVGA, FrameSize.QVGA, FrameSize.VGA
_sizes = {QQVGA:(160,120), QVGA:(320,240), VGA:(640,480)}
_formats = {JPEG:'J', GRAYSCALE:'G', RGB565:'R'}
_cam = _last = _work = None
_live = False
_size, _fmt = QVGA, JPEG
_flip, _mirror, _quality = True, False, 82

def shutdown():
    global _cam, _last, _work
    _last = _work = None
    _scratch[0] = _scratch[1] = None
    if _cam:
        _cam.deinit()
        _cam = None

def reset():
    global _size, _fmt, _flip, _mirror, _quality
    shutdown()
    _size, _fmt, _flip, _mirror, _quality = QVGA, JPEG, True, False, 82

def set_framesize(size):
    global _size
    if size not in _sizes: raise ValueError('QQVGA / QVGA / VGA')
    if _size != size:
        shutdown()
        _size = size

def set_pixformat(fmt):
    global _fmt
    if fmt not in _formats: raise ValueError('JPEG / GRAYSCALE / RGB565')
    if _fmt != fmt:
        shutdown()
        _fmt = fmt

def set_vflip(enable):
    global _flip
    _flip = bool(enable)
    if _cam: _cam.vflip = _flip

def set_hmirror(enable):
    global _mirror
    _mirror = bool(enable)
    if _cam: _cam.hmirror = _mirror

def set_quality(q):
    global _quality
    if not 1 <= q <= 100: raise ValueError('quality 1..100')
    _quality = q
    if _cam: _cam.quality = q

def _open():
    global _cam
    if _cam: return
    _cam = Camera(data_pins=[11,9,8,10,12,18,17,16], pclk_pin=13, vsync_pin=6,
        href_pin=7, sda_pin=4, scl_pin=5, xclk_pin=15, xclk_freq=20000000,
        pixel_format=_fmt, frame_size=_size, jpeg_quality=_quality,
        fb_count=2, grab_mode=GrabMode.LATEST)
    _cam.vflip = _flip
    _cam.hmirror = _mirror
    _cam.brightness = 1

def skip_frames(n=None, *, time=300):
    import time as clock
    _open()
    start = clock.ticks_ms()
    i = 0
    while (i<n if n is not None else clock.ticks_diff(clock.ticks_ms(),start)<time):
        _cam.capture()
        i += 1

def snapshot():
    global _last
    _open()
    if _last and _live and not _last.sent: _last.show()
    data = _cam.capture()
    if not data: raise OSError('Camera timeout')
    w,h = _sizes[_size]
    _last = Image(data,w,h,_fmt)
    return _last

# The S3 firmware duplicates stdout to UART0. Only change that volatile divider
# for a Studio session on this board, then restore it when leaving the session.
_div = None
def _stream(enable):
    global _live, _div
    import machine
    _live = enable
    return  # Legacy board-specific UART optimization disabled.
    reg = machine.mem32
    if enable:
        if _div is None: _div = reg[0x60000014]
        reg[0x60000014] = 0x50000d   # 40 MHz / 13.3125
    elif _div is not None:
        reg[0x60000014] = _div
        _div = None
    else: return
    reg[0x60000080] = reg[0x60000080] | (1 << 31)

def _send(data):
    out = sys.stdout.buffer.write
    delay = time.sleep_us
    for i in range(0,len(data),96):
        out(data[i:i+96])
        delay(355)

class Blob:
    def __init__(self,rect,x,y,n):
        self._rect,self._x,self._y,self._n = rect,x,y,n
    def rect(self): return self._rect
    def cx(self): return self._x
    def cy(self): return self._y
    def pixels(self): return self._n
    def x(self): return self._rect[0]
    def y(self): return self._rect[1]
    def w(self): return self._rect[2]
    def h(self): return self._rect[3]

@micropython.viper
def _mask(src:ptr8, dst:ptr8, n:int, rgb:int, t:ptr8):
    for i in range(n):
        if rgb:
            p = (src[2*i]<<8) | src[2*i+1]
            r = (p>>11)*255//31
            g = ((p>>5)&63)*255//63
            b = (p&31)*255//31
            if r>=t[0] and r<=t[1] and g>=t[2] and g<=t[3] and b>=t[4] and b<=t[5]:
                dst[i] = 1
        else:
            if src[i]>=t[0] and src[i]<=t[1]: dst[i] = 1

@micropython.viper
def _components(mask:ptr8, q:ptr32, w:int, h:int, minimum:int, area:int, out:ptr32) -> int:
    n = w*h
    count = 0
    for start in range(n):
        if mask[start]==0: continue
        mask[start] = 0
        q[0] = start
        head = 0
        tail = 1
        left = w
        right = 0
        top = h
        bottom = 0
        sx = 0
        sy = 0
        while head<tail:
            p = q[head]
            head += 1
            x = p%w
            y = p//w
            if x<left: left = x
            if x>right: right = x
            if y<top: top = y
            if y>bottom: bottom = y
            sx += x
            sy += y
            if x>0 and mask[p-1]:
                mask[p-1] = 0
                q[tail] = p-1
                tail += 1
            if x+1<w and mask[p+1]:
                mask[p+1] = 0
                q[tail] = p+1
                tail += 1
            if y>0 and mask[p-w]:
                mask[p-w] = 0
                q[tail] = p-w
                tail += 1
            if y+1<h and mask[p+w]:
                mask[p+w] = 0
                q[tail] = p+w
                tail += 1
        if tail>=minimum and (right-left+1)*(bottom-top+1)>=area:
            j = count*7
            out[j] = left
            out[j+1] = top
            out[j+2] = right-left+1
            out[j+3] = bottom-top+1
            out[j+4] = sx//tail
            out[j+5] = sy//tail
            out[j+6] = tail
            count += 1
            if count==64: break
    return count

# Viper functions only receive prevalidated frame sizes and byte buffers.
_scratch = [None, None]

def _target(src, size):
    # Alternate two buffers. Never write into the camera driver's memory.
    i = int(src is _scratch[0])
    if _scratch[i] is None or len(_scratch[i]) != size:
        _scratch[i] = bytearray(size)
    return _scratch[i]

@micropython.viper
def _gray(src:ptr8, dst:ptr8, n:int):
    for i in range(n):
        p = (src[2*i]<<8) | src[2*i+1]
        r = (p>>11)*255//31
        g = ((p>>5)&63)*255//63
        b = (p&31)*255//31
        dst[i] = (77*r+150*g+29*b+128)>>8

@micropython.viper
def _hist(src:ptr8, bins:ptr32, w:int, start:int, rw:int, rh:int):
    for y in range(rh):
        p = start+y*w
        for x in range(rw):
            a = src[p+x]
            bins[a] = bins[a]+1

@micropython.viper
def _lut(src:ptr8, dst:ptr8, n:int, table:ptr8):
    for i in range(n):
        dst[i] = table[src[i]]

@micropython.viper
def _diff(src:ptr8, dst:ptr8, n:int, ref:ptr8):
    for i in range(n):
        v = src[i]-ref[i]
        if v<0: v = -v
        dst[i] = v

@micropython.viper
def _kernel(src:ptr8, dst:ptr8, w:int, h:int, op:int, threshold:int):
    # 0 Gaussian, 1 mean, 2 Sobel, 3 min, 4 max. Copy border except Sobel.
    for x in range(w):
        j = w*(h-1)+x
        if op==2:
            dst[x] = 0
            dst[j] = 0
        else:
            dst[x] = src[x]
            dst[j] = src[j]
    for y in range(1,h-1):
        k = y*w
        if op==2:
            dst[k] = 0
            dst[k+w-1] = 0
        else:
            dst[k] = src[k]
            dst[k+w-1] = src[k+w-1]
        for i in range(k+1,k+w-1):
            a = src[i-w-1]
            b = src[i-w]
            c = src[i-w+1]
            d = src[i-1]
            e = src[i]
            f = src[i+1]
            g = src[i+w-1]
            m = src[i+w]
            z = src[i+w+1]
            v = e
            if op==0:
                v = (a+c+g+z+2*(b+d+f+m)+4*e+8)>>4
            elif op==1:
                v = (a+b+c+d+e+f+g+m+z+4)//9
            elif op==2:
                gx = c+2*f+z-a-2*d-g
                gy = g+2*m+z-a-2*b-c
                if gx<0: gx = -gx
                if gy<0: gy = -gy
                v = (gx+gy)>>2
                if v>255: v = 255
                if threshold>0:
                    if v>=threshold: v = 255
                    else: v = 0
            elif op==3:
                if a<v: v=a
                if b<v: v=b
                if c<v: v=c
                if d<v: v=d
                if f<v: v=f
                if g<v: v=g
                if m<v: v=m
                if z<v: v=z
            else:
                if a>v: v=a
                if b>v: v=b
                if c>v: v=c
                if d>v: v=d
                if f>v: v=f
                if g>v: v=g
                if m>v: v=m
                if z>v: v=z
            dst[i] = v

def _otsu(hist):
    n = sum(hist)
    total = sum(i*v for i,v in enumerate(hist))
    left = acc = 0
    best = -1
    level = 0
    for i,v in enumerate(hist):
        if not v: continue
        left += v
        acc += i*v
        if left==n:
            if best<0: level=i
            break
        delta = acc/left - (total-acc)/(n-left)
        score = left*(n-left)*delta*delta
        if score>best:
            best = score
            level = i
    return level

class Image:
    def __init__(self,data,w,h,fmt):
        self.data, self.w, self.h, self.fmt = data,w,h,fmt
        self.sent = False
        self.marks = []
    def width(self): return self.w
    def height(self): return self.h
    def _valid(self):
        if _last is not self: raise ValueError('Frame expired')
        if self.fmt != JPEG and len(self.data) != self.w*self.h*(1 if self.fmt==GRAYSCALE else 2):
            raise ValueError('Unexpected frame length')
    def _check_gray(self):
        self._valid()
        if self.fmt!=GRAYSCALE: raise ValueError('Use GRAYSCALE or to_grayscale()')
    def to_grayscale(self):
        self._valid()
        if self.fmt==JPEG: raise ValueError('Capture RGB565 or GRAYSCALE')
        if self.fmt==RGB565:
            n = self.w*self.h
            dst = _target(self.data,n)
            _gray(self.data,dst,n)
            self.data,self.fmt = dst,GRAYSCALE
        return self
    def get_histogram(self,roi=None):
        self._check_gray()
        import struct
        x,y,w,h = (0,0,self.w,self.h) if roi is None else roi
        if not all(type(i)==int for i in (x,y,w,h)) or x<0 or y<0 or w<1 or h<1 or x+w>self.w or y+h>self.h:
            raise ValueError('Invalid ROI')
        bins = bytearray(1024)
        _hist(self.data,bins,self.w,y*self.w+x,w,h)
        return struct.unpack('<256I',bins)
    def get_threshold(self,roi=None):
        return _otsu(self.get_histogram(roi))
    def get_statistics(self,roi=None):
        hist = self.get_histogram(roi)
        n = sum(hist)
        avg = sum(i*c for i,c in enumerate(hist))/n
        var = sum((i-avg)*(i-avg)*c for i,c in enumerate(hist) if c)/n
        return {'mean':avg, 'stdev':var**0.5, 'min':next(i for i in range(256) if hist[i]),
                'max':next(i for i in range(255,-1,-1) if hist[i])}
    def _map(self,table):
        n = self.w*self.h
        dst = _target(self.data,n)
        _lut(self.data,dst,n,table)
        self.data = dst
        return self
    def binary(self,thresholds=None,invert=False):
        self._check_gray()
        if thresholds is None:
            t = self.get_threshold()
            thresholds = [(t+1,255)] if t<255 else []
        table = bytearray(256)
        for a,b in thresholds:
            if not 0<=a<=b<=255: raise ValueError('Threshold range 0..255')
            for i in range(a,b+1): table[i] = 255
        if invert:
            for i in range(256): table[i] = 255-table[i]
        return self._map(table)
    def histeq(self):
        hist = self.get_histogram()
        low = next(c for c in hist if c)
        den = self.w*self.h-low
        if not den: return self
        table = bytearray(256)
        count = 0
        for i,c in enumerate(hist):
            count += c
            if count: table[i] = ((count-low)*255+den//2)//den
        return self._map(table)
    def difference(self,ref):
        self._check_gray()
        n = self.w*self.h
        if type(ref) not in (bytes,bytearray) or len(ref)!=n:
            raise ValueError('Pass bytes(previous.data) of same grayscale resolution')
        dst = _target(self.data,n)
        _diff(self.data,dst,n,ref)
        self.data = dst
        return self
    def _apply(self,op,passes,threshold=0):
        self._check_gray()
        if type(passes)!=int or not 1<=passes<=8: raise ValueError('passes 1..8')
        if type(threshold)!=int or not 0<=threshold<=255: raise ValueError('threshold 0..255')
        for i in range(passes):
            dst = _target(self.data,self.w*self.h)
            _kernel(self.data,dst,self.w,self.h,op,threshold)
            self.data = dst
        return self
    def gaussian(self,passes=1): return self._apply(0,passes)
    def mean(self,passes=1): return self._apply(1,passes)
    def find_edges(self,threshold=0): return self._apply(2,1,threshold)
    def erode(self,passes=1): return self._apply(3,passes)
    def dilate(self,passes=1): return self._apply(4,passes)
    def opening(self,passes=1): return self.erode(passes).dilate(passes)
    def closing(self,passes=1): return self.dilate(passes).erode(passes)
    def get_pixel(self,x,y):
        self._valid()
        if not 0<=x<self.w or not 0<=y<self.h: raise ValueError('Invalid pixel')
        i = y*self.w+x
        if self.fmt==GRAYSCALE:return self.data[i]
        if self.fmt==JPEG:raise ValueError('Use GRAYSCALE or RGB565')
        p = self.data[i*2]*256+self.data[i*2+1]
        return ((p>>11)*255//31, ((p>>5)&63)*255//63, (p&31)*255//31)
    def find_blobs(self, thresholds, pixels_threshold=20, area_threshold=20):
        global _work
        import struct
        self._valid()
        if self.fmt==JPEG:raise ValueError('Use GRAYSCALE or RGB565')
        n = self.w*self.h
        if not _work or len(_work[0])!=n:
            _work = (bytearray(n),bytearray(n*4),bytearray(64*28))
        mask,q,out = _work
        mask[:] = bytes(n)
        rgb = int(self.fmt==RGB565)
        for t in thresholds:
            if len(t)!=(6 if rgb else 2):raise ValueError('Use (lo,hi) or (r0,r1,g0,g1,b0,b1)')
            _mask(self.data,mask,n,rgb,bytes(t))
        num = _components(mask,q,self.w,self.h,pixels_threshold,area_threshold,out)
        blobs = []
        for i in range(num):
            vals = struct.unpack_from('<7I',out,i*28)
            blobs.append(Blob(vals[:4],*vals[4:]))
        blobs.sort(key=lambda b:b.pixels(),reverse=True)
        return blobs
    def draw_rectangle(self,rect,color=(66,245,170)):
        self.marks.append(('r',tuple(rect),color))
        return self
    def draw_cross(self,x,y,color=(255,184,64),size=6):
        self.marks.append(('x',(x,y,size),color))
        return self
    def show(self):
        self._valid()
        self.sent = True
        if _live:
            header = json.dumps([_formats[self.fmt],self.w,self.h,len(self.data),self.marks])
            _send(('\x1eSV1'+header+'\n').encode())
            _send(self.data)
        return self
