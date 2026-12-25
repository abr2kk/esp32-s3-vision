import sys,time
from pathlib import Path
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,
    QPushButton,QLabel,QMenu,QFileDialog,QSplitter,QPlainTextEdit,QLineEdit,QMessageBox)
from PySide6.QtCore import Qt,QTimer
from PySide6.QtGui import QFont,QTextCursor,QShortcut,QIcon,QPixmap,QPainter,QColor,QPen
from device import Worker,ROOT
from example_catalog import GROUPS
from widgets import Editor,Monitor,Histogram

STYLE="""
QWidget{color:#dce6f2;background:#101722}
QWidget#panel,QWidget#bar,QWidget#bar QLabel,QWidget#panel QLabel{background:#192433}
QWidget#panel{border:1px solid #273445;border-radius:9px}
QLabel{color:#b4c5d8;padding:2px}
QLabel#title{color:#f0f5fc;font-size:17px;font-weight:700}
QLabel#mint{color:#65e7c5;font-weight:600}
QLabel#dim{color:#8fa3bc}
QPushButton{border:1px solid #35475c;background:#223044;border-radius:6px;padding:6px 12px;color:#dae6f4}
QPushButton:hover{background:#31445b;border-color:#608098}
QPushButton:pressed{background:#172232}
QPushButton#run{background:#5fe1bf;border-color:#5fe1bf;color:#092b28;font-weight:700}
QPushButton#run:hover{background:#90f2d3}
QPushButton#stop{color:#ff9a98}
QPushButton:disabled,QPushButton#run:disabled,QPushButton#stop:disabled{background:#1c2838;color:#64778e;border-color:#2c3849}
QPushButton::menu-indicator{width:0}
QPlainTextEdit,QLineEdit{border:0;background:#151e2a;selection-background-color:#305270;color:#e6efff}
QLineEdit{border:1px solid #33455b;border-radius:5px;padding:6px}
QLineEdit:focus{border-color:#65e7c5}
QSplitter::handle{background:#101722}
QMenu{border:1px solid #374b62;background:#1c2a3b;padding:5px}
QMenu::item{padding:7px 26px 7px 14px}
QMenu::item:selected{background:#345270}
QScrollBar:vertical{background:#151e2a;width:10px}
QScrollBar:horizontal{background:#151e2a;height:10px}
QScrollBar::handle{background:#405167;border-radius:4px;min-height:28px;min-width:28px}
QScrollBar::add-line,QScrollBar::sub-line{width:0;height:0}
QToolTip{background:#1c2a3b;color:#eef6ff;border:1px solid #374b62}
"""
def logo():
    pm=QPixmap(72,72)
    pm.fill(Qt.transparent)
    p=QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor('#60e4be'))
    p.drawRoundedRect(2,2,68,68,17,17)
    p.setPen(QPen(QColor('#102736'),6))
    p.drawEllipse(15,15,42,42)
    p.setBrush(QColor('#102736'))
    p.drawEllipse(30,30,12,12)
    p.end()
    return pm

def box(vertical=False,pad=0,name='bar'):
    w=QWidget()
    w.setObjectName(name)
    layout=(QVBoxLayout if vertical else QHBoxLayout)(w)
    layout.setContentsMargins(pad,pad,pad,pad)
    layout.setSpacing(8)
    return w,layout

def label(text,name=''):
    l=QLabel(text)
    l.setObjectName(name)
    return l

def row(layout,*items):
    for x in items:
        if x is None:layout.addStretch()
        else:layout.addWidget(x)

def btn(text,fn=None,name=''):
    b=QPushButton(text)
    b.setObjectName(name)
    if fn:b.clicked.connect(lambda:fn())
    return b

class Studio(QMainWindow):
    def __init__(self,preview=False):
        super().__init__()
        self.resize(1240,830)
        self.setMinimumSize(912,640)
        self.setWindowTitle('S3 Vision Studio P6.4  ·  阈值选择')
        self.setWindowIcon(QIcon(logo()))
        self.path=None
        self.auto=preview
        self.mode='off'
        self.frames=0
        self.last_hist=self.start_t=0
        self.worker=Worker()
        self.worker.log.connect(self.log)
        self.worker.state.connect(self.update_state)
        self.worker.content.connect(lambda s:self.load(s,'main.py  ·  板端'))
        self.worker.frame.connect(self.frame)
        root,v=box(True,12,'root')
        self.setCentralWidget(root)
        bar,h=box(False,10)
        icon=label('')
        icon.setPixmap(logo().scaled(30,30,Qt.KeepAspectRatio,Qt.SmoothTransformation))
        self.status=label('未连接','mint')
        self.connect_btn=btn('连接',self.toggle)
        self.run_btn=btn('▶   运行   F5',self.run,'run')
        self.stop_btn=btn('■   停止',self.stop,'stop')
        self.write_btn=btn('保存到板上',self.write_main)
        row(h,icon,label('S3 Vision Studio','title'),label('  ESP32-S3','dim'),None,
            self.status,self.connect_btn,self.write_btn,self.run_btn,self.stop_btn)
        v.addWidget(bar)
        split=QSplitter(Qt.Horizontal)
        split.setHandleWidth(9)
        left,l=box(True,9,'panel')
        top,t=box()
        self.file=label('','mint')
        self.edit=Editor()
        self.edit.document().modificationChanged.connect(self.file_label)
        self.edit.cursorPositionChanged.connect(self.position)
        ex=btn('示例  ▾')
        self.example_menu=menu=QMenu(ex)
        self.examples=sorted((ROOT/'examples_p1').glob('*.py'))
        self.image_examples=sorted((ROOT/'examples_p2').glob('*.py'))+sorted((ROOT/'examples_p6').glob('*.py'))
        for category,entries in GROUPS:
            submenu=menu.addMenu(category)
            for caption,relative in entries:
                action=submenu.addAction(caption)
                action.setData(relative)
                action.triggered.connect(lambda checked=False,p=ROOT/relative:self.example(p))
        ex.setMenu(menu)
        self.new_btn=btn('新建',self.new_file)
        self.new_btn.setToolTip('新建图像处理脚本  Ctrl+N')
        self.read_btn=btn('读取板端',self.read_main)
        row(t,self.file,None,self.new_btn,ex,btn('打开',self.open_file),btn('另存为',self.save_as),self.read_btn)
        l.addWidget(top)
        l.addWidget(self.edit,1)
        line,ln=box()
        self.pos=label('','dim')
        row(ln,label('Python   /   UTF-8','dim'),None,self.pos)
        l.addWidget(line)
        split.addWidget(left)
        right,r=box(True,9,'panel')
        info,f=box()
        self.fps=label('— FPS','mint')
        self.fps.setMinimumWidth(82)
        self.res=label('等待画面','dim')
        self.snap=btn('保存帧',self.capture)
        self.snap.setEnabled(False)
        self.threshold_dialog=None
        self.threshold_btn=btn('阈值选择',self.open_threshold)
        self.threshold_btn.setToolTip('对照原图调节二值化阈值  Ctrl+T')
        row(f,label('实时图像'),None,self.res,self.fps,self.threshold_btn,self.snap)
        r.addWidget(info)
        self.monitor=Monitor()
        r.addWidget(self.monitor,5)
        self.pixel=label('移动指针查看像素值','dim')
        self.monitor.pixel.connect(self.pixel.setText)
        colors,c=box()
        row(c,label('RGB 分布'),None,self.pixel)
        r.addWidget(colors)
        self.hist=Histogram()
        r.addWidget(self.hist,1)
        split.addWidget(right)
        split.setSizes([640,525])
        terminal,ct=box(True,8,'panel')
        termbar,tb=box()
        self.console=QPlainTextEdit()
        self.console.setReadOnly(True)
        self.console.setFont(QFont('Consolas',10))
        self.console.setMaximumBlockCount(500)
        self.console.setMinimumHeight(42)
        row(tb,label('串口终端'),label('  MicroPython','dim'),None,btn('清空',self.console.clear))
        ct.addWidget(termbar)
        ct.addWidget(self.console,1)
        self.cmd=QLineEdit()
        self.cmd.setPlaceholderText('停止脚本后输入 Python 语句并回车，例如 print(1 + 2)')
        self.cmd.returnPressed.connect(self.command)
        ct.addWidget(self.cmd)
        vertical=QSplitter(Qt.Vertical)
        vertical.setHandleWidth(9)
        vertical.addWidget(split)
        vertical.addWidget(terminal)
        vertical.setSizes([556,176])
        v.addWidget(vertical,1)
        for key,fn in [('F5',self.run),('Shift+F5',self.stop),('Ctrl+N',self.new_file),('Ctrl+O',self.open_file),('Ctrl+S',self.save),('Ctrl+T',self.open_threshold)]:
            QShortcut(key,self,activated=fn)
        self.load(self.examples[0].read_text(encoding='utf8'),self.examples[0].name)
        self.update_state('off')
        self.worker.start()
        self.log('连接原生 USB 口后点击「连接」。F5 运行，Shift+F5 停止。\n')
        if self.auto:QTimer.singleShot(120,self.toggle)
    def log(self,s):
        self.console.moveCursor(QTextCursor.End)
        self.console.insertPlainText(s)
        if self.console.document().characterCount()>80000:
            cur=self.console.textCursor()
            cur.setPosition(0)
            cur.setPosition(40000,QTextCursor.KeepAnchor)
            cur.removeSelectedText()
        self.console.ensureCursorVisible()
    def submit(self,act,arg=''):
        self.update_state('cmd' if act=='cmd' else 'busy')
        self.worker.submit(act,arg)
    def toggle(self):
        if self.mode=='off':self.submit('connect')
        elif self.mode=='ready':self.submit('disconnect')
    def update_state(self,mode):
        self.mode=mode
        ready=mode=='ready'
        self.status.setText({'off':'未连接','ready':'已连接','running':'运行中','cmd':'执行中','busy':'处理中…'}[mode])
        self.connect_btn.setEnabled(ready or mode=='off')
        self.connect_btn.setText('断开' if mode!='off' else '连接')
        for w in (self.write_btn,self.read_btn,self.cmd,self.run_btn):w.setEnabled(ready)
        self.stop_btn.setEnabled(mode in ('running','cmd'))
        if mode in ('off','ready'):self.fps.setText('已暂停' if self.frames else '— FPS')
        if self.auto and ready:
            self.auto=False
            QTimer.singleShot(20,self.run)
    def run(self):
        if self.mode!='ready':return
        self.frames=0
        self.start_t=time.monotonic()
        self.fps.setText('— FPS')
        self.log('▶  '+self.name+'\n')
        self.submit('run',self.edit.toPlainText())
    def stop(self):
        if self.mode in ('running','cmd'):
            self.worker.submit('stop')
            self.update_state('busy')
    def command(self):
        if self.mode=='ready' and self.cmd.text().strip():
            self.submit('cmd',self.cmd.text())
            self.cmd.clear()
    def write_main(self):
        if QMessageBox.question(self,'保存开机脚本','将编辑器内容写入板上的 main.py？\n原脚本将备份为 main.py.bak。下次上电后自动运行。',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)==QMessageBox.Yes:
            self.submit('main',self.edit.toPlainText())
    def read_main(self):
        if self.confirm():self.submit('read')
    def frame(self,packet):
        try:
            self.monitor.attach(packet)
            (fmt,w,h,_,_),_=packet
            now=time.monotonic()
            self.res.setText(str(w)+' × '+str(h)+'  '+{'J':'JPEG','R':'RGB565','G':'GRAY'}[fmt])
            self.snap.setEnabled(True)
            if not self.frames:self.start_t=now
            self.frames+=1
            if now-self.start_t>=1:
                self.fps.setText(f'{(self.frames-1)/(now-self.start_t):.1f} FPS')
                self.frames=1
                self.start_t=now
            if now-self.last_hist>.16:
                self.hist.sample(self.monitor.raw)
                self.last_hist=now
        except Exception as e:self.log(str(e)+'\n')
        finally:self.worker.frame_slots.release()
    def open_threshold(self):
        if self.threshold_dialog is None:
            from threshold import ThresholdDialog
            self.threshold_dialog=ThresholdDialog(self)
        self.threshold_dialog.show()
        self.threshold_dialog.raise_()
        self.threshold_dialog.activateWindow()
    def capture(self):
        frame=self.monitor.img.copy()
        fn,_=QFileDialog.getSaveFileName(self,'保存帧',time.strftime('frame-%Y%m%d-%H%M%S.png'),'PNG (*.png)')
        if fn:self.log(('已保存 '+fn if frame.save(fn) else '保存失败')+'\n')
    def confirm(self):
        if not self.edit.document().isModified():return True
        result=QMessageBox.question(self,'未保存的脚本','保存当前脚本到电脑？',QMessageBox.Save|QMessageBox.Discard|QMessageBox.Cancel)
        if result==QMessageBox.Save:return self.save()
        return result==QMessageBox.Discard
    def load(self,text,name,path=None):
        self.name=name
        self.path=path
        self.edit.setPlainText(text)
        self.edit.document().setModified(False)
        self.file_label()
        self.position()
    def position(self):
        cur=self.edit.textCursor()
        self.pos.setText(f'行 {cur.blockNumber()+1}    列 {cur.positionInBlock()+1}')
    def file_label(self,*args):
        self.file.setText(('●  ' if self.edit.document().isModified() else '')+self.name[:25])
        self.file.setToolTip(str(self.path or self.name))
    def example(self,path):
        if self.confirm():self.load(path.read_text(encoding='utf8'),path.name)
    def new_file(self):
        if self.confirm():
            self.load((ROOT/'templates'/'new.py').read_text(encoding='utf8'),'untitled.py')
    def open_file(self):
        if not self.confirm():return
        f,_=QFileDialog.getOpenFileName(self,'打开脚本','','Python (*.py)')
        if f:
            try:self.load(Path(f).read_text(encoding='utf-8-sig'),Path(f).name,Path(f))
            except Exception as e:self.log(str(e)+'\n')
    def save_as(self):
        f,_=QFileDialog.getSaveFileName(self,'保存脚本',self.name.split(' ')[0],'Python (*.py)')
        if not f:return False
        return self.save(Path(f))
    def save(self,path=None):
        path=path or self.path
        if not path:return self.save_as()
        try:path.write_text(self.edit.toPlainText(),encoding='utf8')
        except Exception as e:
            self.log(str(e)+'\n')
            return False
        self.path=path
        self.name=path.name
        self.edit.document().setModified(False)
        self.file_label()
        return True
    def closeEvent(self,e):
        if not self.confirm():
            e.ignore()
            return
        self.worker.submit('quit')
        if not self.worker.wait(3500):
            e.ignore()
            self.worker.finished.connect(self.close)
            if not self.worker.isRunning():QTimer.singleShot(0,self.close)
            self.edit.document().setModified(False)

if __name__=='__main__':
    app=QApplication(sys.argv)
    app.setFont(QFont('Microsoft YaHei UI',10))
    app.setStyleSheet(STYLE)
    gray='--gray-preview' in sys.argv
    example=next((a.partition('=')[2] for a in sys.argv if a.startswith('--example=')),None)
    valid={path for _,items in GROUPS for _,path in items}
    if example is not None and example not in valid:
        raise SystemExit('Unknown example')
    win=Studio(gray or '--preview' in sys.argv)
    if example:
        win.example(ROOT/example)
    elif gray:
        win.example(ROOT/'examples_fast'/'gray_preview.py')
    win.show()
    if '--threshold' in sys.argv:
        QTimer.singleShot(300,win.open_threshold)
    sys.exit(app.exec())
