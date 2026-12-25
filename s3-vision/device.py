import threading,queue,time
from pathlib import Path
from PySide6.QtCore import QThread,Signal
from link import Link,ports

ROOT=Path(__file__).resolve().parent

class Worker(QThread):
    state=Signal(str)
    log=Signal(str)
    frame=Signal(object)
    content=Signal(str)
    def __init__(self):
        super().__init__()
        self.jobs=queue.Queue()
        self.halt=threading.Event()
        self.dev=None
        # USB may deliver several complete frames in a single read.
        # Absorb short bursts without queuing unlimited work for Qt.
        self.frame_slots=threading.BoundedSemaphore(8)
        self.ending=False
    def submit(self,action,data=''):
        if action in ('stop','quit'):
            self.halt.set()
            if action=='stop':return
            self.ending=True
        self.jobs.put((action,data))
    def disconnect(self):
        if self.dev:
            try:
                try:self.dev.s.write(b'\x02')
                finally:self.dev.close()
            except Exception:pass
            self.dev=None
        self.state.emit('off')
    def play(self,code):
        s=self.dev
        self.state.emit('running')
        s.reset()
        s.program(code)
        logs=''
        t=time.monotonic()
        for packet in s.receive():
            if self.halt.is_set():
                s.stop()
                self.log.emit('已停止\n')
                break
            if packet[0]=='frame' and self.frame_slots.acquire(blocking=False):
                self.frame.emit(packet[1:])
            elif packet[0]=='text':
                logs=(logs+packet[1])[-8192:]
            if logs and time.monotonic()-t>.08:
                self.log.emit(logs)
                logs=''
                t=time.monotonic()
        if logs:self.log.emit(logs)
    def run(self):
        while True:
            try:action,arg=self.jobs.get(timeout=.7)
            except queue.Empty:
                if self.dev and self.dev.s.port not in ports(monitoring=True):
                    self.log.emit('USB 已断开\n')
                    self.disconnect()
                continue
            if action=='quit':
                self.disconnect()
                return
            if self.ending:continue
            try:
                if action=='disconnect':
                    self.disconnect()
                    continue
                if action=='connect':
                    candidates=ports()
                    if not candidates:raise OSError('未找到原生 USB 口，请连接板子的 USB / OTG 口。')
                    self.dev=Link(candidates[0])
                    about=self.dev.connect()
                    self.dev.reset()
                    self.log.emit(candidates[0]+'  ·  '+about.split(' mpy')[0]+'\n')
                    self.log.emit(self.dev.machine+' · 使用固件内置接口\n')
                elif action=='run':
                    self.play(arg)
                elif action=='main':
                    changed=self.dev.upload('main.py',arg.encode('utf8'),True)
                    self.log.emit('已保存 main.py，下次上电运行\n' if changed else 'main.py 与板上一致\n')
                elif action=='read':
                    result=self.dev.execute("import os,binascii;print(binascii.b2a_base64(open('main.py','rb').read()).decode() if 'main.py' in os.listdir() else '-')",12)
                    if result.strip()==b'-':self.log.emit('板上还没有 main.py\n')
                    else:
                        import base64
                        self.content.emit(base64.b64decode(result).decode('utf8'))
                elif action=='cmd':
                    self.log.emit('>>> '+arg+'\n')
                    self.dev.start("exec("+repr(arg)+")")
                    for item in self.dev.receive():
                        if self.halt.is_set():
                            self.dev.stop()
                            break
                        if item[0]=='text':
                            self.log.emit(item[1])
                            time.sleep(.002)
            except Exception as e:
                self.log.emit(str(e).replace('\r','')+'\n')
                if action=='connect':
                    self.disconnect()
                elif self.dev:
                    try:self.dev.stop()
                    except Exception:self.disconnect()
            self.halt.clear()
            if self.dev:self.state.emit('ready')
