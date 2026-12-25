import re, keyword, math
from PySide6.QtCore import Qt,QRect,QSize,Signal,QPointF
from PySide6.QtGui import (QSyntaxHighlighter,QColor,QFont,QPainter,QPen,QTextFormat,
                            QTextCursor,QImage,QPainterPath,QKeySequence)
from PySide6.QtWidgets import QPlainTextEdit,QTextEdit,QWidget

class PythonColors(QSyntaxHighlighter):
    tokens=re.compile(r"""#[^\n]*|'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"|\b\d+(?:\.\d+)?\b|\b\w+\b""")
    def highlightBlock(self,line):
        for m in self.tokens.finditer(line):
            s=m.group()
            c=None
            if s.startswith('#'):c='#83a0a8'
            elif s[0] in ("'",'"'):c='#c5df8a'
            elif s[0].isdigit() or s.isupper():c='#ffbe85'
            elif s in keyword.kwlist:c='#cbacff'
            elif s in ('sensor','time','print','range','len','machine'):c='#66ddc4'
            elif line[m.end():].startswith('('):c='#8cc9ff'
            if c:self.setFormat(m.start(),len(s),QColor(c))

class Gutter(QWidget):
    def paintEvent(self,event):
        ed=self.parent()
        p=QPainter(self)
        p.fillRect(self.rect(),QColor('#151e2a'))
        p.setFont(ed.font())
        b=ed.firstVisibleBlock()
        while b.isValid():
            y=int(ed.blockBoundingGeometry(b).translated(ed.contentOffset()).top())
            if y>self.height():break
            p.setPen(QColor('#89edce' if ed.textCursor().blockNumber()==b.blockNumber() else '#66788e'))
            p.drawText(0,y,self.width()-12,ed.fontMetrics().height(),Qt.AlignRight|Qt.AlignVCenter,str(b.blockNumber()+1))
            b=b.next()
        p.end()

class Editor(QPlainTextEdit):
    def __init__(self):
        super().__init__()
        self.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.setFont(QFont('Consolas',12))
        self.setTabStopDistance(4*self.fontMetrics().horizontalAdvance(' '))
        self.setViewportMargins(54,8,0,0)
        self.gutter=Gutter(self)
        self.updateRequest.connect(lambda *args:self.gutter.update())
        self.cursorPositionChanged.connect(self.highlight)
        self.colors=PythonColors(self.document())
        self.highlight()
    def resizeEvent(self,event):
        super().resizeEvent(event)
        self.gutter.setGeometry(0,8,52,self.height()-8)
    def highlight(self):
        line=QTextEdit.ExtraSelection()
        line.format.setBackground(QColor('#1e2e3e'))
        line.format.setProperty(QTextFormat.FullWidthSelection,True)
        line.cursor=self.textCursor()
        line.cursor.clearSelection()
        self.setExtraSelections([line])
        self.gutter.update()
    def keyPressEvent(self,event):
        if event.key()==Qt.Key_Tab and not self.textCursor().hasSelection():
            self.insertPlainText(' '*(4-self.textCursor().positionInBlock()%4))
        elif event.key()==Qt.Key_Return:
            cur=self.textCursor()
            before=cur.block().text()[:cur.positionInBlock()]
            indent=re.match(r'\s*',before)[0]
            self.insertPlainText('\n'+indent+('    ' if before.rstrip().endswith(':') else ''))
        else:super().keyPressEvent(event)

class Monitor(QWidget):
    pixel=Signal(str)
    def __init__(self):
        super().__init__()
        self.raw=QImage()
        self.fmt=None
        self.img=QImage()
        self.setMinimumSize(260,178)
        self.setMouseTracking(True)
    def attach(self,packet):
        (fmt,w,h,n,marks),b=packet
        if fmt=='J':
            im=QImage.fromData(b,'JPEG')
        elif fmt=='G':
            im=QImage(b,w,h,w,QImage.Format_Grayscale8).copy()
        else:
            import array
            pixels=array.array('H',b)
            pixels.byteswap()
            im=QImage(pixels.tobytes(),w,h,w*2,QImage.Format_RGB16).copy()
        if im.isNull() or im.size()!=QSize(w,h):raise ValueError('解码失败')
        self.raw=im
        self.fmt=fmt
        self.img=im.convertToFormat(QImage.Format_RGB32)
        if marks:
            p=QPainter(self.img)
            try:
                for shape,values,color in marks:
                    p.setPen(QPen(QColor(*color),1))
                    if shape=='r':
                        x,y,a,d=values
                        p.drawRect(x,y,a-1,d-1)
                    if shape=='x':
                        x,y,r=values
                        p.drawLine(x-r,y,x+r,y)
                        p.drawLine(x,y-r,x,y+r)
            finally:p.end()
        self.update()
    def area(self):
        size=self.img.size().scaled(self.size(),Qt.KeepAspectRatio)
        return QRect((self.width()-size.width())//2,(self.height()-size.height())//2,size.width(),size.height())
    def paintEvent(self,event):
        p=QPainter(self)
        p.fillRect(self.rect(),QColor('#0b121b'))
        if self.img.isNull():
            p.setPen(QColor('#7f95ac'))
            p.drawText(self.rect(),Qt.AlignCenter,'运行采集脚本后显示画面')
        else:
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            p.drawImage(self.area(),self.img)
        p.end()
    def mouseMoveEvent(self,e):
        if self.raw.isNull():return
        a=self.area()
        if not a.contains(e.pos()):return
        x=int((e.pos().x()-a.x())*self.raw.width()/a.width())
        y=int((e.pos().y()-a.y())*self.raw.height()/a.height())
        c=self.raw.pixelColor(x,y)
        self.pixel.emit(f'X {x}   Y {y}       RGB   {c.red()}   {c.green()}   {c.blue()}')

class Histogram(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumHeight(45)
        self.setMaximumHeight(100)
        self.data=[]
    def sample(self,img):
        from PIL import Image
        im=img.convertToFormat(QImage.Format_RGB888)
        data=Image.frombytes('RGB',(im.width(),im.height()),bytes(im.constBits()),'raw','RGB',im.bytesPerLine(),1)
        h=data.histogram()
        self.data=[[math.sqrt(sum(h[j+i:j+i+4])) for i in range(0,256,4)] for j in (0,256,512)]
        self.update()
    def paintEvent(self,event):
        p=QPainter(self)
        p.fillRect(self.rect(),QColor('#111a26'))
        p.setPen(QColor('#223040'))
        for i in range(1,8):p.drawLine(i*self.width()//8,0,i*self.width()//8,self.height())
        if self.data:
            limit=max(max(arr) for arr in self.data) or 1
            p.setRenderHint(QPainter.Antialiasing)
            for col,arr in zip(('#ff807c','#63e4ad','#7daaff'),self.data):
                path=QPainterPath(QPointF(0,self.height()))
                for i,v in enumerate(arr):path.lineTo(i*(self.width()-1)/63,self.height()-v*(self.height()-4)/limit)
                path.lineTo(self.width(),self.height())
                p.fillPath(path,QColor('#30'+col[1:]))
                p.setPen(QPen(QColor(col),1.4))
                p.drawPath(path)
        p.end()
