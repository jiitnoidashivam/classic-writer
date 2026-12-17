"""One paginated Qt document, with independent display magnification."""
import math
from PyQt5.QtCore import Qt,QSizeF,QRectF,QTimer,pyqtSignal,QSettings
from PyQt5.QtGui import QColor,QPainter,QTextCursor,QTextCharFormat,QTransform
from PyQt5.QtWidgets import QTextEdit,QGraphicsScene,QGraphicsView,QFrame
from hindi import hinglish,remington,KEYS,suggestions

class PaperEdit(QTextEdit):
    choicesChanged=pyqtSignal(str,object,int)
    def __init__(self):
        super().__init__()
        self.page=QSizeF(794,1123)
        self.typing_family=None;self.mode='English';self.reset_composition()
        self.setFrameShape(QFrame.NoFrame)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setLineWrapMode(QTextEdit.FixedPixelWidth)
        self.highlight_timer=QTimer(self)
        self.highlight_timer.setSingleShot(True)
        self.highlight_timer.timeout.connect(self.update_highlights)
        self.textChanged.connect(lambda:self.highlight_timer.start(160) if getattr(self,'hide_highlights',False) else None)
    def update_highlights(self):
        from PyQt5.QtGui import QTextFormat
        key=QTextFormat.UserProperty+580
        keep=[s for s in self.extraSelections() if not s.format.property(key)]
        if getattr(self,'hide_highlights',False):
            b=self.document().begin()
            while b.isValid():
                it=b.begin()
                while not it.atEnd():
                    f=it.fragment()
                    if f.charFormat().hasProperty(QTextFormat.BackgroundBrush):
                        s=QTextEdit.ExtraSelection();s.cursor=QTextCursor(self.document())
                        s.cursor.setPosition(f.position());s.cursor.setPosition(f.position()+f.length(),QTextCursor.KeepAnchor)
                        s.format.setBackground(QColor(getattr(self,'paperColor','#ffffff')))
                        s.format.setProperty(key,True);keep.append(s)
                    it+=1
                b=b.next()
        self.setExtraSelections(keep)
    def reset_composition(self):
        self.raw='';self.start=-1;self.previous='';self.options=();self.choice=0
        self.choicesChanged.emit('',(),0)
    def ranked(self,raw):
        choices=list(suggestions(raw));remembered=QSettings('ClassicWriter','ClassicWriter').value('hinglish/'+raw.lower())
        if remembered in choices:choices.remove(remembered);choices.insert(0,remembered)
        return choices
    def choose(self,index,commit=True):
        if not 0<=index<len(self.options):return
        c=self.textCursor()
        if c.hasSelection() or c.position()!=self.start+len(self.previous):self.reset_composition();return
        c.setPosition(self.start,QTextCursor.KeepAnchor)
        if c.selectedText()!=self.previous:self.reset_composition();return
        text=self.options[index];c.joinPreviousEditBlock();c.insertText(text);c.endEditBlock()
        self.setTextCursor(c);self.previous=text;self.choice=index
        if commit:
            QSettings('ClassicWriter','ClassicWriter').setValue('hinglish/'+self.raw.lower(),text)
            self.reset_composition()
        else:self.choicesChanged.emit(self.raw,self.options,index)
    def event(self,event):
        from PyQt5.QtCore import QEvent
        if event.type()==QEvent.KeyPress and getattr(self,'raw','') and self.mode=='Hinglish' and event.key() in (Qt.Key_Tab,Qt.Key_Backtab):
            self.keyPressEvent(event);return True
        return super().event(event)
    def viewportEvent(self,event):
        from PyQt5.QtCore import QEvent
        if event.type()==QEvent.ToolTip and not getattr(self,'tips',True):return True
        return super().viewportEvent(event)
    def mousePressEvent(self,event):
        self.reset_composition();super().mousePressEvent(event)
    def keep_typing_family(self):
        if self.typing_family and self.mode=='English' and not self.textCursor().hasSelection() and self.currentFont().family()!=self.typing_family:
            fmt=QTextCharFormat();fmt.setFontFamily(self.typing_family);self.mergeCurrentCharFormat(fmt)
    def mouseReleaseEvent(self,event):
        super().mouseReleaseEvent(event)
        self.keep_typing_family()
    def focusOutEvent(self,event):
        self.reset_composition();super().focusOutEvent(event)
    def keyPressEvent(self,event):
        text=event.text();c=self.textCursor()
        shortcut=event.modifiers() & (Qt.ControlModifier|Qt.AltModifier|Qt.MetaModifier)
        if not self.isReadOnly() and not shortcut and text and text.isprintable():self.keep_typing_family()
        if self.isReadOnly() or shortcut or self.mode=='English':
            self.reset_composition();super().keyPressEvent(event);return
        same=bool(self.raw) and not c.hasSelection() and c.position()==self.start+len(self.previous)
        if same:
            check=QTextCursor(c);check.setPosition(self.start,QTextCursor.KeepAnchor);same=check.selectedText()==self.previous
        if not same:self.reset_composition()
        if same and self.mode=='Hinglish' and self.options:
            if event.key() in (Qt.Key_Tab,Qt.Key_Backtab,Qt.Key_Up,Qt.Key_Down):
                step=-1 if event.key() in (Qt.Key_Backtab,Qt.Key_Up) else 1
                self.choose((self.choice+step)%len(self.options),False);return
            if Qt.Key_1<=event.key()<=Qt.Key_9 and event.key()-Qt.Key_1<len(self.options):
                self.choose(event.key()-Qt.Key_1);return
            if event.key() in (Qt.Key_Return,Qt.Key_Enter) and self.choice:
                self.choose(self.choice);return
            if text==' ' and self.choice:self.choose(self.choice)
        if event.key()==Qt.Key_Backspace and same:new_raw=self.raw[:-1]
        elif len(text)==1 and ((self.mode=='Hinglish' and text.isascii() and text.isalpha()) or (self.mode=='Remington' and text in KEYS)):
            new_raw=self.raw+text
        else:self.reset_composition();super().keyPressEvent(event);return
        if same:
            c.joinPreviousEditBlock();c.setPosition(self.start,QTextCursor.KeepAnchor)
        else:c.beginEditBlock();self.start=c.selectionStart()
        fmt=QTextCharFormat(c.charFormat());fmt.setFontFamily('Noto Serif Devanagari')
        self.options=self.ranked(new_raw) if new_raw and self.mode=='Hinglish' else ()
        self.choice=0;result=self.options[0] if self.options else remington(new_raw)
        c.insertText(result,fmt);c.endEditBlock();self.setTextCursor(c)
        self.raw=new_raw;self.previous=result
        self.choicesChanged.emit(new_raw,self.options,0)
    def set_paper(self,width,height,margin):
        self.page=QSizeF(width,height)
        self.setFixedWidth(width)
        self.setLineWrapColumnOrWidth(width)
        doc=self.document()
        if abs(doc.documentMargin()-margin)>0.01:doc.setDocumentMargin(margin)
        if doc.pageSize()!=self.page:doc.setPageSize(self.page)
        self.fit_pages()
    def fit_pages(self,*unused):
        doc=self.document()
        if doc.pageSize()!=self.page:doc.setPageSize(self.page)
        height=math.ceil(self.page.height()*max(1,doc.pageCount()))
        if height!=self.height():self.setFixedHeight(height)
        self.viewport().update()
    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,'page') and self.document().pageSize()!=self.page:self.document().setPageSize(self.page)
    def paintEvent(self,event):
        super().paintEvent(event)
        h=int(self.page.height())
        if not h:return
        p=QPainter(self.viewport());p.setPen(QColor('#8497aa'))
        if getattr(self,'grid',False):
            p.save();p.setPen(QColor(70,112,161,54))
            margin=round(self.document().documentMargin())
            r=event.rect()
            for x in range(margin,self.width()-margin,24):p.drawLine(x,r.top(),x,r.bottom())
            for y in range((r.top()//24)*24,r.bottom()+1,24):p.drawLine(margin,y,self.width()-margin,y)
            p.restore()
        offset=self.verticalScrollBar().value()
        if getattr(self,'watermark',None) or getattr(self,'page_border',None):
            for i in range(max(0,(event.rect().top()+offset)//h),min(self.document().pageCount(),(event.rect().bottom()+offset)//h+1)):
                p.save();p.translate(0,i*h-offset)
                if getattr(self,'page_border',None):
                    p.setPen(QColor(self.page_border));p.drawRect(26,26,self.width()-52,h-52)
                if getattr(self,'watermark',None):
                    p.translate(self.width()/2,h/2);p.rotate(-35)
                    font=p.font();font.setPointSize(50);p.setFont(font)
                    p.setPen(QColor(100,100,100,60));p.drawText(-self.width()//2,-65,self.width(),130,Qt.AlignCenter,self.watermark)
                p.restore()
        if getattr(self,'line_numbers',False):
            p.save()
            font=p.font();font.setPointSize(8);p.setFont(font)
            layout=self.document().documentLayout()
            block=self.document().begin()
            while block.isValid():
                top=layout.blockBoundingRect(block).top()-offset
                if top>event.rect().bottom():break
                lines=block.layout()
                for j in range(lines.lineCount()):
                    line=lines.lineAt(j)
                    y=round(top+line.y()+line.ascent())
                    if y>=event.rect().top():p.drawText(10,y,str(block.firstLineNumber()+j+1))
                block=block.next()
            p.restore()
        lo=max(1,(event.rect().top()+offset)//h);hi=min(self.document().pageCount(),(event.rect().bottom()+offset)//h+1)
        for i in range(lo,hi+1):
            if i>=self.document().pageCount():break
            y=i*h-offset
            if getattr(self,'gaps',True):
                p.fillRect(0,y-4,self.width(),9,QColor('#c4d3e4'));p.drawLine(0,y-5,self.width(),y-5);p.drawLine(0,y+5,self.width(),y+5)
            else:p.drawLine(0,y,self.width(),y)
        p.end()

class PaperView(QGraphicsView):
    BASE_SCALE=1.4
    def __init__(self,editor,ruler):
        super().__init__()
        self.setScene(QGraphicsScene(self));self.setFrameShape(QFrame.NoFrame)
        self.setViewportUpdateMode(QGraphicsView.FullViewportUpdate)
        self.setStyleSheet('QScrollBar:vertical{width:18px;background:#d0e2f7}QScrollBar::handle:vertical{min-height:35px;border:1px solid #8ea9cb;border-radius:3px;background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #edf6ff,stop:.5 #c5d8ef,stop:1 #dbeaff)}')
        self.setAlignment(Qt.AlignHCenter|Qt.AlignTop)
        self.sheet=self.scene().addWidget(editor);self.guide=self.scene().addWidget(ruler)
        self.sheet.setPos(0,26);self.guide.setPos(0,2)
        self.setRenderHints(QPainter.TextAntialiasing|QPainter.SmoothPixmapTransform)
        self.setResizeAnchor(QGraphicsView.AnchorViewCenter)
        self.sheet.geometryChanged.connect(self.bounds)
    def drawBackground(self,painter,rect):
        from PyQt5.QtGui import QLinearGradient
        painter.save()
        painter.resetTransform()
        area=self.viewport().rect()
        gradient=QLinearGradient(0,0,0,area.height())
        for stop,color in [(0,'#a4c2e6'),(.25,'#83a6d1'),(.74,'#527bac'),(1,'#648fca')]:
            gradient.setColorAt(stop,QColor(color))
        painter.fillRect(area,gradient)
        from PyQt5.QtGui import QPainterPath
        path=QPainterPath()
        path.moveTo(0,0)
        path.lineTo(area.width()*.22,0)
        path.quadTo(area.width()*.1,area.height()*.053,0,area.height()*.17)
        path.closeSubpath()
        painter.fillPath(path,QColor(237,246,255,48))
        painter.restore()
        page=self.sheet.sceneBoundingRect()
        for i in range(5,0,-1):
            painter.setPen(QColor(14,42,78,12+5*(5-i)))
            painter.drawRect(page.adjusted(-i,-i,i,i))
    def bounds(self):
        self.setSceneRect(self.sheet.sceneBoundingRect().adjusted(-12,-26,12,18))
    def zoom(self,percent):
        scale=self.BASE_SCALE*percent/100
        self.setTransform(QTransform.fromScale(scale,scale))
    def follow(self,rect):
        self.ensureVisible(self.sheet.mapRectToScene(QRectF(rect)),16,20)
