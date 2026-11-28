"""One paginated Qt document, with independent display magnification."""
import math
from PyQt5.QtCore import Qt,QSizeF,QRectF,QTimer
from PyQt5.QtGui import QColor,QPainter,QTextCursor,QTextCharFormat,QTransform
from PyQt5.QtWidgets import QTextEdit,QGraphicsScene,QGraphicsView,QFrame
from hindi import hinglish,remington,KEYS,candidates

class PaperEdit(QTextEdit):
    def __init__(self):
        super().__init__()
        self.page=QSizeF(794,1123)
        self.mode='English';self.reset_composition()
        self.setFrameShape(QFrame.NoFrame)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setLineWrapMode(QTextEdit.FixedPixelWidth)
    def reset_composition(self):
        self.raw='';self.start=-1;self.previous=''
    def mousePressEvent(self,event):
        self.reset_composition();super().mousePressEvent(event)
    def focusOutEvent(self,event):
        self.reset_composition();super().focusOutEvent(event)
    def keyPressEvent(self,event):
        text=event.text();c=self.textCursor()
        shortcut=event.modifiers() & (Qt.ControlModifier|Qt.AltModifier|Qt.MetaModifier)
        if self.isReadOnly() or shortcut or self.mode=='English':
            self.reset_composition();super().keyPressEvent(event);return
        same=bool(self.raw) and not c.hasSelection() and c.position()==self.start+len(self.previous)
        if same:
            check=QTextCursor(c);check.setPosition(self.start,QTextCursor.KeepAnchor);same=check.selectedText()==self.previous
        if not same:self.reset_composition()
        if event.key()==Qt.Key_Tab and same and self.mode=='Hinglish':
            alternatives=candidates(self.raw)
            index=(alternatives.index(self.previous)+1)%len(alternatives) if self.previous in alternatives else 0
            replacement=alternatives[index];c.joinPreviousEditBlock();c.setPosition(self.start,QTextCursor.KeepAnchor);c.insertText(replacement);c.endEditBlock()
            self.setTextCursor(c);self.previous=replacement;return
        if event.key()==Qt.Key_Backspace and same:new_raw=self.raw[:-1]
        elif len(text)==1 and ((self.mode=='Hinglish' and text.isascii() and text.isalpha()) or (self.mode=='Remington' and text in KEYS)):
            new_raw=self.raw+text
        else:self.reset_composition();super().keyPressEvent(event);return
        if same:
            c.joinPreviousEditBlock();c.setPosition(self.start,QTextCursor.KeepAnchor)
        else:c.beginEditBlock();self.start=c.selectionStart()
        fmt=QTextCharFormat(c.charFormat());fmt.setFontFamily('Noto Serif Devanagari')
        result=(hinglish if self.mode=='Hinglish' else remington)(new_raw)
        c.insertText(result,fmt);c.endEditBlock();self.setTextCursor(c)
        self.raw=new_raw;self.previous=result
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
        offset=self.verticalScrollBar().value()
        lo=max(1,(event.rect().top()+offset)//h);hi=min(self.document().pageCount(),(event.rect().bottom()+offset)//h+1)
        for i in range(lo,hi+1):
            if i>=self.document().pageCount():break
            y=i*h-offset
            p.fillRect(0,y-4,self.width(),9,QColor('#c4d3e4'));p.drawLine(0,y-5,self.width(),y-5);p.drawLine(0,y+5,self.width(),y+5)
        p.end()

class PaperView(QGraphicsView):
    BASE_SCALE=1.4
    def __init__(self,editor,ruler):
        super().__init__()
        self.setScene(QGraphicsScene(self));self.setBackgroundBrush(QColor('#c4d3e4'))
        self.setAlignment(Qt.AlignHCenter|Qt.AlignTop)
        self.sheet=self.scene().addWidget(editor);self.guide=self.scene().addWidget(ruler)
        self.sheet.setPos(0,26);self.guide.setPos(0,2)
        self.setRenderHints(QPainter.TextAntialiasing|QPainter.SmoothPixmapTransform)
        self.setResizeAnchor(QGraphicsView.AnchorViewCenter)
        self.sheet.geometryChanged.connect(self.bounds)
    def bounds(self):
        self.setSceneRect(self.sheet.sceneBoundingRect().adjusted(-12,-26,12,18))
    def zoom(self,percent):
        scale=self.BASE_SCALE*percent/100
        self.setTransform(QTransform.fromScale(scale,scale))
    def follow(self,rect):
        self.ensureVisible(self.sheet.mapRectToScene(QRectF(rect)),16,20)
