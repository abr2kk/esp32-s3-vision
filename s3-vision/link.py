"""Raw REPL over native USB CDC. One owner for all serial IO."""
import os
import time
import serial
from serial.tools.list_ports import comports

def ports(*, monitoring=False):
    selected = os.environ.get('S3_VISION_PORT', '').strip().upper()
    found = [p.device for p in comports()
             if (p.vid, p.pid) == (0x303a, 0x4001)
             and (not selected or p.device.upper() == selected)]
    if not monitoring and len(found) > 1:
        raise OSError('检测到多块板子，请只连接一块或设置 S3_VISION_PORT。')
    return found

class Link:
    def __init__(self,port):
        s = serial.Serial(None,115200,timeout=.04,write_timeout=2)
        s.dtr=True
        s.rts=False
        s.port=port
        s.open()
        if hasattr(s,'set_buffer_size'):s.set_buffer_size(rx_size=256*1024)
        self.s=s
        self.buf=bytearray()

    def read_to(self,marker,timeout=4):
        until=time.monotonic()+timeout
        while True:
            i=self.buf.find(marker)
            if i>=0:
                result=bytes(self.buf[:i])
                del self.buf[:i+len(marker)]
                return result
            if time.monotonic()>until:
                raise TimeoutError('串口响应超时 '+repr(bytes(self.buf[-150:])))
            self.buf.extend(self.s.read(self.s.in_waiting or 1))

    def raw(self,timeout=1):
        self.buf.clear()
        self.s.reset_input_buffer()
        self.s.write(b'\r\x03\x03')
        time.sleep(.10)
        self.s.write(b'\r\x01')
        self.read_to(b'raw REPL; CTRL-B to exit\r\n>',timeout)

    def start(self,code):
        data=code.encode('utf8')
        if any(c in data for c in (1,2,3,4,5)):raise ValueError('脚本中有串口控制字符')
        for i in range(0,len(data),160):
            self.s.write(data[i:i+160])
            time.sleep(.009)
        self.s.write(b'\x04')
        self.read_to(b'OK',3)

    def execute(self,code,timeout=6):
        self.start(code)
        out=self.read_to(b'\x04',timeout)
        err=self.read_to(b'\x04>',timeout)
        if err: raise RuntimeError(err.decode('utf8','replace'))
        return out

    def connect(self):
        self.raw(2)
        about=self.execute("import sys,os,esp32;print(sys.implementation.name,os.uname().release,esp32.Partition(esp32.Partition.RUNNING).info()[4])").decode().strip()
        if not (about.startswith('micropython ') and about.endswith(' mpy')):
            raise RuntimeError('请使用此板的 MicroPython 分区')
        self.machine=self.execute("import os;print(os.uname().machine)").decode().strip()
        self.native=self.machine.startswith('S3 Vision ')
        if not self.native:
            raise RuntimeError('请使用 S3 Vision 原生固件，已取消连接。')
        return about

    def reset(self):
        self.buf.clear()
        self.s.write(b'\x04')
        self.read_to(b'raw REPL; CTRL-B to exit\r\n>',5)

    def upload(self,name,data,backup=False):
        if name=='sensor.py' and getattr(self,'native',False):return False
        import hashlib
        if name not in ('sensor.py','main.py'):raise ValueError(name)
        if not data or len(data)>131072:raise ValueError('请使用 1 到 131072 字节的脚本')
        digest=hashlib.sha256(data).hexdigest()
        same=self.execute(f"""import os,hashlib
def _sum(n):
    with open(n,'rb') as f:return hashlib.sha256(f.read()).digest().hex()
print('{name}' in os.listdir() and _sum('{name}')=='{digest}')""")
        if same.strip()==b'True':return False
        self.execute("_file=open('.sv-upload','wb')")
        try:
            for i in range(0,len(data),3072):
                self.execute("_file.write("+repr(data[i:i+3072])+")")
        finally:self.execute("_file.close()")
        self.execute(f"""assert _sum('.sv-upload')=='{digest}'
with open('.sv-upload') as f:compile(f.read(),'{name}','exec')
if {backup} and '{name}' in os.listdir():
    with open('{name}','rb') as f,open('{name}.bak','wb') as b:b.write(f.read())
os.rename('.sv-upload','{name}')""")
        return True

    def program(self,code):
        # The wrapper restores UART and releases camera even on Ctrl-C.
        self.start("import sensor\ntry:\n sensor._stream(True)\n exec(compile("+repr(code)+",'script.py','exec'),{'__name__':'__main__'})\nfinally:\n sensor._stream(False)\n sensor.shutdown()")

    def receive(self):
        """Yield ('frame', meta, data) or ('text', string) or ('idle',) until EOF."""
        import json
        buf=self.buf
        meta=None
        while True:
            if meta is not None:
                n=meta[3]
                if len(buf)>=n:
                    yield 'frame',meta,bytes(buf[:n])
                    del buf[:n]
                    meta=None
                    continue
            elif buf:
                if buf[0]==4:
                    del buf[0]
                    err=self.read_to(b'\x04>',3)
                    if err:raise RuntimeError(err.decode('utf8','replace').replace('\r',''))
                    return
                if buf.startswith(b'\x1eSV1'):
                    i=buf.find(b'\n')
                    if i>0:
                        meta=json.loads(buf[4:i])
                        fmt,w,h,n,marks=meta
                        if fmt not in ('J','R','G') or not (0<w<=640 and 0<h<=480 and 0<n<=640*480*2):
                            raise ValueError('帧头错误')
                        del buf[:i+1]
                        continue
                    if len(buf)>32768:raise ValueError('帧头过长')
                elif buf[0]!=30 or len(buf)>=4:
                    end=min([j for j in (buf.find(b'\x04'),buf.find(b'\x1e',1),buf.find(b'\n')+1) if j>0] or [0])
                    if not end and len(buf)>4096:end=4096
                    if end:
                        yield 'text',bytes(buf[:end]).decode('utf8','replace').replace('\r','')
                        del buf[:end]
                        continue
            data=self.s.read(min(self.s.in_waiting,32768) or 1)
            if data:buf.extend(data)
            else:yield 'idle',

    def stop(self):
        self.raw(3)
        self.execute("import sensor;sensor._stream(False);sensor.shutdown()")

    def close(self):
        self.s.close()
