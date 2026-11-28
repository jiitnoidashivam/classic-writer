#!/usr/bin/python3
import sys
from pathlib import Path
from PyQt5 import sip
from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import (QColor,QFont,QIcon,QPainter,QPen,QTextDocument,QTextCursor,QTextCharFormat,QKeySequence)
from PyQt5.QtWidgets import *
from PyQt5.QtPrintSupport import QPrinter,QPrintDialog
from files import read_docx,save
from art import FIGURES, icon as draw_icon

STYLE="""
QMainWindow {background:#b4c7db} QWidget {font-family:'Carlito','DejaVu Sans';font-size:10pt;color:#172c47}
QWidget#top {background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #e6eff9,stop:.48 #cadaef,stop:1 #b9cee6)}
QLabel#title {font-size:11pt;color:#223c5c}
QToolButton,QPushButton {background:transparent;border:1px solid transparent;border-radius:3px;padding:2px}
QToolButton:hover,QPushButton:hover {background:#ffebad;border-color:#d5a64b}
QToolButton:checked,QToolButton:pressed {background:#ffd47c;border-color:#c49a46}
QPushButton#orb {padding:0;color:#fff;font-size:10pt;font-weight:bold;border:2px solid #819ab2;border-radius:21px;background:qradialgradient(cx:.4,cy:.3,radius:.9,fx:.35,fy:.25,stop:0 #93b6df,stop:.65 #345e93,stop:1 #193959)}
QTabBar::tab {background:transparent;padding:4px 12px;border:1px solid transparent}
QTabBar::tab:selected {background:#e9f3fc;border:1px solid #9bb2ca;border-bottom-color:#e9f3fc;border-top-left-radius:4px;border-top-right-radius:4px}
QStackedWidget#ribbon {border:1px solid #9cb5ce;border-radius:4px;background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #eef6fd,stop:.54 #dfecf9,stop:1 #c3d8ef)}
QFrame#group {border-right:1px solid #a9bfd7} QLabel#caption {color:#496480;font-size:9pt}
QComboBox {background:white;border:1px solid #a2b3c6;padding:1px 3px}
QScrollArea {background:#a6b8ca;border:0} QTextEdit#sheet {background:white;color:#141414;border:1px solid #8b9dae;selection-background-color:#b2cbe7}
QStatusBar {background:#d6e5f4} QMenu {background:#f6faff;border:1px solid #8199b4} QMenu::item {padding:5px 22px} QMenu::item:selected {background:#ffe6a3}
"""
class Ruler(QWidget):
    def paintEvent(self,event):
        p=QPainter(self);w=self.width();p.fillRect(self.rect(),QColor('#d5dce3'));p.fillRect(round(w*.1),0,round(w*.8),20,QColor('#fffdf7'))
        for i in range(65):
            x=round(w*(.1+.8*i/64))
            p.setPen(QColor('#71808c'));p.drawLine(x,17,x,13 if i%4 else 9)
            if i%8==0 and i: p.setFont(QFont('Sans',7));p.drawText(x+2,10,str(i//8))

class Editor(QMainWindow):
    def __init__(self):
        super().__init__()
        self.path=None;self.source=None;self.zoom=100;self.margin=60
        self.resize(1150,810)
        main=QWidget();self.setCentralWidget(main);layout=QVBoxLayout(main);layout.setContentsMargins(0,0,0,0);layout.setSpacing(0)
        top=QWidget();top.setObjectName('top');layout.addWidget(top);rows=QVBoxLayout(top);rows.setContentsMargins(5,1,5,3);rows.setSpacing(0)
        header=QHBoxLayout();rows.addLayout(header)
        self.orb=QPushButton('File');self.orb.setObjectName('orb');self.orb.setFixedSize(44,44);header.addWidget(self.orb)
        quick=QHBoxLayout();header.addLayout(quick);self.title=QLabel();self.title.setObjectName('title');self.title.setAlignment(Qt.AlignCenter);header.addWidget(self.title,1);header.addSpacing(128)
        self.tabs=QTabBar();self.tabs.setExpanding(False);self.tabs.setDrawBase(False);rows.addWidget(self.tabs)
        self.ribbon=QStackedWidget();self.ribbon.setObjectName('ribbon');self.ribbon.setFixedHeight(92);rows.addWidget(self.ribbon)
        self.tabs.currentChanged.connect(self.ribbon.setCurrentIndex)
        self.scroll=QScrollArea();self.scroll.setWidgetResizable(True);layout.addWidget(self.scroll,1)
        self.canvas=QWidget();self.canvas.setStyleSheet('QWidget#canvas {background:#aabccd}');self.canvas.setObjectName('canvas');self.scroll.setWidget(self.canvas)
        paper=QVBoxLayout(self.canvas);paper.setAlignment(Qt.AlignHCenter|Qt.AlignTop);paper.setSpacing(7);paper.setContentsMargins(12,7,12,18)
        self.ruler=Ruler();self.ruler.setFixedHeight(18);paper.addWidget(self.ruler)
        self.edit=QTextEdit();self.edit.setObjectName('sheet');self.edit.setAcceptRichText(False);self.edit.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.edit.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff);paper.addWidget(self.edit)
        self.edit.cursorPositionChanged.connect(self.cursor_changed)
        self.actions={};self.filemenu=QMenu(self)
        def act(name,fn,key='',symbol=None):
            a=QAction(name,self);a.setToolTip(name+(' ('+key+')' if key else ''))
            if key:a.setShortcut(QKeySequence(key))
            a.triggered.connect(lambda checked=False:fn());self.addAction(a);self.actions[name]=a
            if symbol:a.setIcon(self.style().standardIcon(symbol))
            return a
        for name,fn,key,icon in [('New',self.new,'Ctrl+N',QStyle.SP_FileIcon),('Open…',self.open_dialog,'Ctrl+O',QStyle.SP_DirOpenIcon),('Save',self.save,'Ctrl+S',QStyle.SP_DialogSaveButton),('Save As…',lambda:self.save(True),'F12',None),('Print…',self.print_doc,'Ctrl+P',None),('Export PDF…',self.pdf,'',None),('Close',self.close,'Ctrl+W',None)]:
            self.filemenu.addAction(act(name,fn,key,icon))
        self.orb.clicked.connect(lambda:self.filemenu.exec_(self.orb.mapToGlobal(self.orb.rect().bottomLeft())))
        for name,fn,key in [('Undo',self.edit.undo,'Ctrl+Z'),('Redo',self.edit.redo,'Ctrl+Y'),('Cut',self.edit.cut,'Ctrl+X'),('Copy',self.edit.copy,'Ctrl+C'),('Paste',self.edit.paste,'Ctrl+V'),('Select All',self.edit.selectAll,'Ctrl+A')]:
            act(name,fn,key)
        def tool(row,name,label=None):
            b=QToolButton();b.setDefaultAction(self.actions[name]);b.setFocusPolicy(Qt.NoFocus)
            if label:b.setText(label)
            if name in FIGURES:
                b.setIcon(draw_icon(name));b.setIconSize(QSize(18,18))
                b.setToolButtonStyle(Qt.ToolButtonTextBesideIcon if name in ('Cut','Copy','Find','Replace') else Qt.ToolButtonIconOnly)
            elif name!='Save':b.setToolButtonStyle(Qt.ToolButtonTextOnly)
            if label and name in ('Bold','Italic','Underline','Strikeout'):b.setText(label)
            row.addWidget(b);return b
        for key,sym in [('Save',None),('Undo','↶'),('Redo','↷')]:tool(quick,key,sym)
        def tab(name):
            panel=QWidget();h=QHBoxLayout(panel);h.setContentsMargins(4,2,2,1);h.setSpacing(1);self.ribbon.addWidget(panel);self.tabs.addTab(name);return h
        def group(h,name):
            box=QFrame();box.setObjectName('group');h.addWidget(box);v=QVBoxLayout(box);v.setContentsMargins(5,1,5,0);v.setSpacing(0)
            top=QHBoxLayout();low=QHBoxLayout();top.setSpacing(2);low.setSpacing(2);v.addLayout(top,1);v.addLayout(low,1)
            l=QLabel(name);l.setObjectName('caption');l.setAlignment(Qt.AlignCenter);v.addWidget(l);return top,low
        def command(row,name,fn,key='',label=None):
            act(name,fn,key);return tool(row,name,label)
        h=tab('Home');a,b=group(h,'Clipboard');paste=tool(a,'Paste');paste.setIconSize(QSize(30,30));paste.setToolButtonStyle(Qt.ToolButtonTextBesideIcon);tool(b,'Cut');tool(b,'Copy')
        a,b=group(h,'Font');self.fonts=QFontComboBox();self.fonts.setFixedWidth(128);a.addWidget(self.fonts)
        self.sizes=QComboBox();self.sizes.setEditable(True);self.sizes.addItems('8 9 10 11 12 14 16 18 20 24 28 36 48 72'.split());self.sizes.setFixedWidth(52);a.addWidget(self.sizes)
        self.fonts.activated[str].connect(lambda f:self.format('family',f));self.sizes.activated[str].connect(self.font_size);self.sizes.lineEdit().returnPressed.connect(lambda:self.font_size(self.sizes.currentText()))
        for n,k,t in [('Bold','Ctrl+B','B'),('Italic','Ctrl+I','I'),('Underline','Ctrl+U','U'),('Strikeout','','ab')]:
            btn=command(b,n,lambda n=n:self.toggle(n),k,t);self.actions[n].setCheckable(True)
            f=btn.font();f.setBold(n=='Bold');f.setItalic(n=='Italic');f.setUnderline(n=='Underline');f.setStrikeOut(n=='Strikeout');btn.setFont(f)
        command(b,'Font color',lambda:self.color(False),'','A ▾');command(b,'Highlight',lambda:self.color(True),'','▰ ▾')
        a,b=group(h,'Paragraph')
        for n,val,key,row in [('Left',Qt.AlignLeft,'L',a),('Center',Qt.AlignHCenter,'E',a),('Right',Qt.AlignRight,'R',b),('Justify',Qt.AlignJustify,'J',b)]:
            command(row,n,lambda val=val:self.edit.setAlignment(val),'Ctrl+'+key)
        a,b=group(h,'Styles')
        for n,sz,bold,row in [('Normal',11,False,a),('Title',26,False,a),('Heading 1',18,True,b),('Heading 2',14,True,b)]:
            style_btn=command(row,n,lambda sz=sz,bold=bold:self.apply_style(sz,bold))
            style_btn.setStyleSheet('QToolButton {background:white;border:1px solid #acbdce;color:#315e8b;padding:2px 6px;font: '+('bold ' if bold else '')+'11pt serif} QToolButton:hover {border:1px solid #d39833}')
        a,b=group(h,'Editing');command(a,'Find',self.find,'Ctrl+F');command(b,'Replace',self.replace,'Ctrl+H');h.addStretch()
        h=tab('Insert');a,b=group(h,'Text');command(a,'Date',lambda:self.edit.insertPlainText(__import__('datetime').date.today().isoformat()))
        command(b,'Symbol…',self.symbol);a,b=group(h,'Breaks');command(a,'Line break',lambda:self.edit.textCursor().insertText('\u2028'),'Shift+Return');h.addStretch()
        h=tab('Page Layout');a,b=group(h,'Paragraph alignment')
        for n,row in [('Left',a),('Center',a),('Right',b),('Justify',b)]:tool(row,n)
        a,b=group(h,'Page Setup');command(a,'Page margins…',self.page_margins);h.addStretch()
        h=tab('Review');a,b=group(h,'Proofing');command(a,'Word count',lambda:QMessageBox.information(self,'Word count',self.counts()));h.addStretch()
        h=tab('View');a,b=group(h,'Show / Hide');command(a,'Ruler',lambda:self.ruler.setVisible(self.ruler.isHidden()));a,b=group(h,'Zoom')
        for name,val,row in [('Zoom out',-10,a),('Zoom in',10,a),('100%',0,b)]:command(row,name,lambda val=val:self.set_zoom(self.zoom+val if val else 100))
        h.addStretch()
        self.stat=QLabel();self.statusBar().addWidget(self.stat,1);self.pct=QLabel();self.statusBar().addPermanentWidget(self.pct)
        self.slider=QSlider(Qt.Horizontal);self.slider.setRange(60,160);self.slider.setValue(100);self.slider.setFixedWidth(108);self.slider.valueChanged.connect(self.set_zoom);self.statusBar().addPermanentWidget(self.slider)
        self.setStyleSheet(STYLE);self.install_doc(self.blank());self.tabs.setCurrentIndex(0)
    def blank(self):
        doc=QTextDocument();doc.setDefaultFont(QFont('Carlito',11));return doc
    def install_doc(self,doc):
        doc.setParent(self.edit);old=self.edit.document();self.edit.setDocument(doc)
        if not sip.isdeleted(old) and old.parent() is self.edit:old.deleteLater()
        self.margin=(doc.property("marginTwips") or 1440)*2.54/1440*30;self.zoom=100;doc.setDocumentMargin(self.margin);doc.setModified(False)
        doc.contentsChanged.connect(self.status);doc.modificationChanged.connect(self.status)
        doc.documentLayout().documentSizeChanged.connect(self.fit_height)
        self.set_zoom(100);self.base_font=QFont(doc.defaultFont());self.status();self.cursor_changed();self.edit.setFocus()
    def fit_height(self,*args):
        self.edit.setFixedHeight(max(int(910*self.zoom/100),int(self.edit.document().size().height())+6))
    def set_zoom(self,value):
        value=max(60,min(160,value));self.edit.zoomInF((value-self.zoom)*.11) if hasattr(self.edit,'zoomInF') else self.edit.zoomIn(round(value*.11)-round(self.zoom*.11))
        self.zoom=value;self.slider.blockSignals(True);self.slider.setValue(value);self.slider.blockSignals(False)
        width=int(752*value/100);self.edit.setFixedWidth(width);self.ruler.setFixedWidth(width);self.edit.document().setDocumentMargin(self.margin*value/100)
        self.pct.setText(str(value)+'%');self.fit_height()
    def cursor_changed(self):
        if not hasattr(self,'sizes'):return
        f=self.edit.currentFont();self.fonts.setCurrentFont(f);self.sizes.setCurrentText(str(round(f.pointSizeF() or 11)))
        for n,v in [('Bold',f.bold()),('Italic',f.italic()),('Underline',f.underline()),('Strikeout',f.strikeOut())]:self.actions[n].setChecked(v)
        if self.edit.hasFocus():
            r=self.edit.cursorRect();self.scroll.ensureVisible(self.edit.x()+r.center().x(),self.edit.y()+r.center().y(),20,35)
    def counts(self):
        t=self.edit.toPlainText();return f'Words: {len(t.split())}     Characters: {len(t)}'
    def status(self,*args):
        n=(self.path or self.source);name=n.name if n else 'Document1'
        title=name+(' *' if self.edit.document().isModified() else '')+'  –  Classic Writer'
        self.title.setText(title);self.setWindowTitle(title);self.stat.setText('  '+self.counts())
    def format(self,kind,val):
        f=QTextCharFormat()
        if kind=='family':f.setFontFamily(val)
        elif kind=='size':f.setFontPointSize(val)
        elif kind=='foreground':f.setForeground(val)
        elif kind=='background':f.setBackground(val)
        self.edit.mergeCurrentCharFormat(f);self.edit.setFocus()
    def toggle(self,n):
        f=QTextCharFormat();old=self.edit.currentFont()
        if n=='Bold':f.setFontWeight(QFont.Normal if old.bold() else QFont.Bold)
        elif n=='Italic':f.setFontItalic(not old.italic())
        elif n=='Underline':f.setFontUnderline(not old.underline())
        else:f.setFontStrikeOut(not old.strikeOut())
        self.edit.mergeCurrentCharFormat(f);self.edit.setFocus()
    def font_size(self,s):
        try:v=float(s)
        except ValueError:return
        if 1<=v<=300:self.format('size',v)
    def color(self,bg):
        c=QColorDialog.getColor(QColor('yellow' if bg else 'black'),self)
        if c.isValid():self.format('background' if bg else 'foreground',c)
    def apply_style(self,size,bold):
        c=self.edit.textCursor();c.select(QTextCursor.BlockUnderCursor);f=QTextCharFormat();f.setFontPointSize(size);f.setFontWeight(QFont.Bold if bold else QFont.Normal);c.mergeCharFormat(f);c.clearSelection();self.edit.setTextCursor(c);self.edit.mergeCurrentCharFormat(f);self.edit.setFocus()
    def page_margins(self):
        doc=self.edit.document()
        previous=doc.property('marginTwips') or 1440
        cm,ok=QInputDialog.getDouble(self,'Page margins','All sides (centimetres)',previous*2.54/1440,0.5,5,2)
        if ok:
            doc.setProperty('marginTwips',round(cm*1440/2.54));self.margin=cm*30;self.set_zoom(self.zoom);doc.setModified(True)
    def symbol(self):
        s,ok=QInputDialog.getItem(self,'Insert symbol','Symbol',['©','®','™','₹','€','°','±','×','÷','π','→','✓'],0,True)
        if ok:self.edit.insertPlainText(s)
    def find(self):
        s,ok=QInputDialog.getText(self,'Find','Find text')
        if ok and s and not self.edit.find(s):
            c=self.edit.document().find(s)
            if c.isNull():QMessageBox.information(self,'Find','No match.')
            else:self.edit.setTextCursor(c)
    def replace(self):
        s,ok=QInputDialog.getText(self,'Replace all','Find text')
        if not ok or not s:return
        replacement,ok=QInputDialog.getText(self,'Replace all','Replace with')
        if not ok:return
        c=QTextCursor(self.edit.document());c.beginEditBlock();found=self.edit.document().find(s,c)
        while not found.isNull():
            found.insertText(replacement);found=self.edit.document().find(s,found)
        c.endEditBlock()
    def discard(self):
        if not self.edit.document().isModified():return True
        result=QMessageBox.question(self,'Classic Writer','Save changes before continuing?',QMessageBox.Save|QMessageBox.Discard|QMessageBox.Cancel,QMessageBox.Save)
        return result==QMessageBox.Discard or (result==QMessageBox.Save and self.save())
    def new(self):
        if self.discard():self.path=self.source=None;self.install_doc(self.blank())
    def open_dialog(self):
        path,_=QFileDialog.getOpenFileName(self,'Open document','','Documents (*.docx *.txt)')
        if path:self.load(Path(path))
    def load(self,path):
        if not self.discard():return False
        doc=self.blank()
        try:
            if path.suffix.lower()=='.docx':read_docx(path,doc)
            elif path.suffix.lower()=='.txt':doc.setPlainText(path.read_text(encoding='utf-8-sig'))
            else:raise ValueError('Supported formats are DOCX and UTF-8 text.')
        except Exception as e:QMessageBox.warning(self,'Could not open document',str(e));return False
        self.source=path if path.suffix.lower()=='.docx' else None;self.path=None if self.source else path
        self.install_doc(doc)
        if self.source:self.statusBar().showMessage('DOCX text and direct formatting imported. Save creates a separate copy.',10000)
        return True
    def save(self,choose=False):
        dest=self.path
        if choose or not dest:
            suggested=dest or (self.source.with_name(self.source.stem+' - edited.docx') if self.source else Path('Document1.docx'))
            name,flt=QFileDialog.getSaveFileName(self,'Save document',str(suggested),'Word document (*.docx);;Text (*.txt)')
            if not name:return False
            dest=Path(name);dest=dest if dest.suffix else dest.with_suffix('.txt' if '*.txt' in flt else '.docx')
        if self.source and self.source.resolve()==dest.resolve():
            QMessageBox.warning(self,'Choose a different file','This editor imports a subset of DOCX. Choose a new name to preserve the original.');return False
        try:
            copy=self.edit.document().clone();copy.setDefaultFont(self.base_font);copy.setProperty('marginTwips',self.edit.document().property('marginTwips'));save(dest,copy)
        except Exception as e:QMessageBox.warning(self,'Save failed',str(e));return False
        self.path=dest;self.edit.document().setModified(False);self.status();return True
    def print_doc(self):
        p=QPrinter(QPrinter.HighResolution)
        if QPrintDialog(p,self).exec_()==QDialog.Accepted:self.edit.document().print_(p)
    def pdf(self):
        name,_=QFileDialog.getSaveFileName(self,'Export PDF','Document.pdf','PDF (*.pdf)')
        if name:
            p=QPrinter(QPrinter.HighResolution);p.setOutputFormat(QPrinter.PdfFormat);p.setOutputFileName(name if name.lower().endswith('.pdf') else name+'.pdf');self.edit.document().print_(p)
    def closeEvent(self,event):
        event.accept() if self.discard() else event.ignore()

def main():
    app=QApplication(sys.argv);app.setStyle('Fusion');app.setApplicationName('Classic Writer')
    args=[a for a in sys.argv[1:] if a!='--'];windows=[]
    for name in args or [None]:
        window=Editor();windows.append(window);window.show()
        if name:window.load(Path(name))
    sys.exit(app.exec_())
if __name__=='__main__':main()
