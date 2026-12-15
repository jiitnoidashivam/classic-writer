#!/usr/bin/python3
import sys
from pathlib import Path
from PyQt5 import sip
from PyQt5.QtCore import Qt, QSize,QSettings
from PyQt5.QtGui import (QColor,QFont,QIcon,QPainter,QPen,QTextDocument,QTextCursor,QTextCharFormat,QKeySequence)
from PyQt5.QtWidgets import *
from PyQt5.QtPrintSupport import QPrinter,QPrintDialog
from paper import PaperEdit, PaperView
from typefaces import load_fonts,import_font
from PyQt5.QtGui import QFontDatabase
from commands import Commands
from keyboard import Keyboard
from ribbon_ui import Ribbon, Tabs, QuickBar, OfficeButton
from files import read_docx,save,copy_properties,PAGES
from art import FIGURES, icon as draw_icon

STYLE="""
QMainWindow {background:#b4c7db} QWidget {font-family:'Carlito','DejaVu Sans';font-size:13pt;color:#172c47}
QLabel#caption {background:transparent} QWidget#top {background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #e6eff9,stop:.48 #e6f0fc,stop:1 #d1e3f8)}
QLabel#title {font-size:11pt;color:#223c5c}
QToolButton,QPushButton {background:transparent;border:1px solid transparent;border-radius:3px;padding:2px}
QToolButton:hover,QPushButton:hover {background:#ffebad;border-color:#d5a64b}
QToolButton:checked,QToolButton:pressed {background:#ffd47c;border-color:#c49a46}
QPushButton#orb {padding:0;color:#fff;font-size:13pt;font-weight:bold;border:2px solid #819ab2;border-radius:21px;background:qradialgradient(cx:.4,cy:.3,radius:.9,fx:.35,fy:.25,stop:0 #93b6df,stop:.65 #345e93,stop:1 #193959)}
QTabBar::tab {background:transparent;padding:4px 12px;border:1px solid transparent}
QTabBar::tab:selected {background:#e9f3fc;border:1px solid #9bb2ca;border-bottom-color:#e9f3fc;border-top-left-radius:4px;border-top-right-radius:4px}
QStackedWidget#ribbon {border:0;background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #d8e5f6,stop:.18 #c8d8eb,stop:1 #e4f3fb)}
QFrame#group {border-right:1px solid #bdcee0} QLabel#caption {color:#496480;font-size:11pt}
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

class Editor(Commands,QMainWindow):
    def __init__(self):
        super().__init__()
        self.people=[];self.record=0;self.brush_format=None;self.path=None;self.source=None;self.zoom=100;self.margin=60
        load_fonts()
        self.resize(1250,820)
        main=QWidget();self.setCentralWidget(main);layout=QVBoxLayout(main);layout.setContentsMargins(0,0,0,0);layout.setSpacing(0)
        top=QWidget();top.setObjectName('top');layout.addWidget(top)
        rows=QVBoxLayout(top);rows.setContentsMargins(0,0,0,0);rows.setSpacing(0)
        self.quick=QuickBar(self)
        rows.addWidget(self.quick)
        self.title=self.quick.title
        tabrow=QWidget()
        tabrow.setStyleSheet('background:#bfdcfc')
        tabstrip=QHBoxLayout(tabrow)
        tabstrip.setContentsMargins(58,0,0,0)
        self.tabs=Tabs()
        tabstrip.addWidget(self.tabs,1)
        help_button=QToolButton()
        help_button.setText('?')
        help_button.setToolTip('Classic Writer Help')
        help_button.setStyleSheet('background:#397ccb;color:white;border-radius:8px;font:bold 12px "Liberation Sans"')
        help_button.setFixedSize(16,16)
        help_button.clicked.connect(lambda:self.keyboard.help())
        tabstrip.addWidget(help_button)
        rows.addWidget(tabrow)
        self.ribbon=QStackedWidget();self.ribbon.setObjectName('ribbon');self.ribbon.setFixedHeight(108);rows.addWidget(self.ribbon)
        self.orb=OfficeButton(top)
        self.tabs.currentChanged.connect(self.ribbon.setCurrentIndex)
        self.ruler=Ruler();self.ruler.setFixedSize(794,18)
        self.edit=PaperEdit();self.edit.setObjectName('sheet');self.edit.setAcceptRichText(False)
        self.choice_bar=QWidget();self.choice_bar.setStyleSheet('background:#f4f8ff');layout.addWidget(self.choice_bar)
        strip=QHBoxLayout(self.choice_bar);strip.setContentsMargins(8,2,8,2)
        self.choice_label=QLabel();strip.addWidget(self.choice_label);self.choice_buttons=[]
        for index in range(9):
            button=QToolButton();button.setFocusPolicy(Qt.NoFocus);button.setCheckable(True)
            button.clicked.connect(lambda checked=False,index=index:self.edit.choose(index))
            strip.addWidget(button);self.choice_buttons.append(button)
        strip.addStretch();self.choice_bar.hide();self.edit.choicesChanged.connect(self.show_choices)
        self.scroll=PaperView(self.edit,self.ruler);layout.addWidget(self.scroll,1)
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
        self.orb.clicked.connect(self.office_menu)
        for name,fn,key in [('Undo',self.edit.undo,'Ctrl+Z'),('Redo',self.edit.redo,'Ctrl+Y'),('Cut',self.edit.cut,'Ctrl+X'),('Copy',self.edit.copy,'Ctrl+C'),('Paste',self.edit.paste,'Ctrl+V'),('Select All',self.edit.selectAll,'Ctrl+A')]:
            act(name,fn,key)
        def tool(row,name,label=None):
            b=QToolButton();b.setDefaultAction(self.actions[name]);b.setFocusPolicy(Qt.NoFocus)
            if label:b.setText(label)
            if name in FIGURES:
                b.setIcon(draw_icon(name));b.setIconSize(QSize(22,22))
                b.setToolButtonStyle(Qt.ToolButtonTextBesideIcon if name in ('Cut','Copy','Find','Replace') else Qt.ToolButtonIconOnly)
            elif name!='Save':b.setToolButtonStyle(Qt.ToolButtonTextOnly)
            if label and name in ('Bold','Italic','Underline','Strikeout'):b.setText(label)
            row.addWidget(b);return b
        self.quick.setup()
        self.orb.raise_()
        def tab(name):
            panel=QWidget();h=QHBoxLayout(panel);h.setContentsMargins(4,2,2,1);h.setSpacing(1)
            sc=QScrollArea();sc.setWidgetResizable(True);sc.setFrameShape(QFrame.NoFrame);sc.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff);sc.setWidget(panel);panel.setAutoFillBackground(False);sc.setStyleSheet('QScrollArea {background:transparent} QToolButton {font-size:11pt;padding:1px} QScrollBar:horizontal {height:9px}');sc.viewport().setAutoFillBackground(False)
            self.ribbon.addWidget(sc);self.tabs.addTab(name);return h
        def group(h,name):
            box=QFrame();box.setObjectName('group');h.addWidget(box);v=QVBoxLayout(box);v.setContentsMargins(5,1,5,0);v.setSpacing(0)
            top=QHBoxLayout();low=QHBoxLayout();top.setSpacing(2);low.setSpacing(2);v.addLayout(top,1);v.addLayout(low,1)
            l=QLabel(name);l.setObjectName('caption');l.setAlignment(Qt.AlignCenter);v.addWidget(l);return top,low
        def command(row,name,fn,key='',label=None):
            act(name,fn,key);return tool(row,name,label)
        self.fonts=QComboBox();self.fonts.setEditable(True);self.populate_fonts()
        self.sizes=QComboBox();self.sizes.setEditable(True)
        self.sizes.addItems('8 9 10 11 12 14 16 18 20 22 24 26 28 36 48 72'.split())
        self.fonts.lineEdit().returnPressed.connect(lambda:self.pick_family(self.fonts.currentText()))
        self.fonts.activated[str].connect(self.pick_family)
        self.sizes.activated[str].connect(self.font_size)
        self.sizes.lineEdit().returnPressed.connect(lambda:self.font_size(self.sizes.currentText()))
        for n,k in [('Bold','Ctrl+B'),('Italic','Ctrl+I'),('Underline','Ctrl+U'),('Strikeout','')]:
            act(n,lambda n=n:self.toggle(n),k).setCheckable(True)
        act('Format Painter',self.paint_format)
        act('Font color',lambda:self.color(False))
        act('Highlight',lambda:self.color(True))
        act('Grow Font',lambda:self.step_size(1))
        act('Shrink Font',lambda:self.step_size(-1))
        self.actions['Grow Font'].setShortcuts([QKeySequence('Ctrl+Shift+.'),QKeySequence('Ctrl+Shift+>'),QKeySequence('Ctrl+>')])
        self.actions['Shrink Font'].setShortcuts([QKeySequence('Ctrl+Shift+,'),QKeySequence('Ctrl+Shift+<'),QKeySequence('Ctrl+<')])
        act('Subscript',lambda:self.baseline(False))
        act('Superscript',lambda:self.baseline(True))
        act('Change Case',self.change_case,'Shift+F3')
        act('Clear Formatting',self.clipboard_clear,'Ctrl+Space')
        for n,val,key in [('Left',Qt.AlignLeft,'L'),('Center',Qt.AlignHCenter,'E'),('Right',Qt.AlignRight,'R'),('Justify',Qt.AlignJustify,'J')]:
            act(n,lambda val=val:self.edit.setAlignment(val),'Ctrl+'+key)
        act('Bullets',lambda:self.list_style(False))
        act('Numbering',lambda:self.list_style(True))
        act('Line Spacing',lambda:self.number_setting('spacing'))
        act('Show/Hide ¶',self.show_marks,'Ctrl+Shift+8')
        for n,sz,bold in [('Normal',14,False),('Title',26,False),('Heading 1',18,True),('Heading 2',16,True)]:
            act(n,lambda sz=sz,bold=bold:self.apply_style(sz,bold))
        act('Find',self.find,'Ctrl+F')
        act('Replace',self.replace,'Ctrl+H')
        def register(items):
            for name,fn in items:act(name,fn)
        register([('Page Break', self.page_break)])
        register([('Table', self.insert_table)])
        register([('Picture', self.picture)])
        register([('Hyperlink', lambda: self.annotate('Hyperlink'))])
        register([(n, lambda n=n: self.page_text(n)) for n in ('Header', 'Footer', 'Page Number')])
        register([('Date & Time', lambda: self.edit.insertPlainText(__import__('datetime').date.today().isoformat()))])
        register([('Symbol', self.symbol)])
        register([('Margins', self.page_margins), ('Orientation', lambda: self.page_size('Orientation')), ('Size', lambda: self.page_size('Size'))])
        register([('Indent', lambda: self.number_setting('indent')), ('Spacing After', lambda: self.number_setting('after'))])
        register([('Table of Contents', self.contents)])
        register([('Insert Footnote', lambda: self.note('footnote')), ('Insert Endnote', lambda: self.note('endnote'))])
        register([('Insert Citation', self.cite), ('Bibliography', self.bibliography)])
        register([('Insert Caption', self.caption)])
        register([('Select Recipients', self.load_recipients)])
        register([('Insert Merge Field', self.merge_field)])
        register([('Preview Results', self.merge_preview)])
        register([('Finish & Merge', self.finish_merge)])
        register([('Spelling', self.spelling), ('Word Count', lambda: QMessageBox.information(self, 'Word Count', self.counts())), ('Set Language', self.proof_language)])
        register([('New Comment', lambda: self.annotate('New Comment'))] + [(n, lambda n=n: self.comment_action(n)) for n in ('Delete', 'Previous', 'Next')])
        register([('Compare', self.compare)])
        register([('Full Screen Reading', self.reading)])
        register([('Ruler', lambda: self.ruler.setVisible(self.ruler.isHidden()))])
        register([('Zoom', lambda: self.number_setting('zoom')), ('100%', lambda: self.set_zoom(100)), ('Page Width', lambda: self.set_zoom(int((self.scroll.viewport().width() - 38) * 100 / (self.paper_dimensions()[0] * self.scroll.BASE_SCALE))))])
        register([('Switch Windows', self.switch_window)])
        self.controls=Ribbon(self,act)
        def section(h,title,active):
            upper,lower=group(h,title)
            for i,(name,func) in enumerate(active):
                command(upper if i%2==0 else lower,name,func)
        h=tab('Design');section(h,'Table Styles',[('Shading',lambda:self.table_command('Shading'))]);h.addStretch()
        h=tab('Layout');section(h,'Table',[('Select Cell',lambda:self.table_command('Select Cell'))])
        section(h,'Rows & Columns',[(n,lambda n=n:self.table_command(n)) for n in ('Insert Above','Insert Below','Insert Left','Insert Right','Delete Row','Delete Column')]);h.addStretch()
        h=tab('Format');section(h,'Size',[('Picture Size',self.resize_picture)]);h.addStretch()
        self.context_indices=[7,8,9]
        for idx in self.context_indices:self.tabs.setTabVisible(idx,False)
        for name,key in [('Page Break','Ctrl+Return'),('Hyperlink','Ctrl+K'),('New Comment','Ctrl+Alt+M'),('Spelling','F7'),('Insert Footnote','Ctrl+Alt+F'),('Insert Endnote','Ctrl+Alt+D')]:self.actions[name].setShortcut(QKeySequence(key))
        for label,sequence,fn in [('Single spacing','Ctrl+1',lambda:self.block_change('spacing',100)),('Double spacing','Ctrl+2',lambda:self.block_change('spacing',200)),('1.5 spacing','Ctrl+5',lambda:self.block_change('spacing',150)),('Heading one','Ctrl+Alt+1',lambda:self.apply_style(18,True)),('Heading two','Ctrl+Alt+2',lambda:self.apply_style(16,True)),('Application menu','Alt+F',self.office_menu)]:
            act(label,fn,sequence)
        for idx,key in enumerate(['H','N','P','S','M','R','W']):
            act('Activate '+self.tabs.tabText(idx),lambda idx=idx:self.tabs.setCurrentIndex(idx),'Alt+'+key)
        act('Line Break',lambda:self.edit.textCursor().insertText('\u2028'),'Shift+Return')
        self.stat=QLabel();self.statusBar().addWidget(self.stat,1);self.statusBar().messageChanged.connect(lambda msg:self.stat.setVisible(not msg));self.pct=QLabel();self.statusBar().addPermanentWidget(self.pct)
        self.input_mode=QComboBox();self.input_mode.setAccessibleName('Typing mode');self.input_mode.setToolTip('Hinglish: click a spelling or press its number. Tab cycles. Space accepts the highlighted word.');self.input_mode.addItems(['English','Hinglish → हिंदी','Remington → हिंदी']);self.statusBar().addPermanentWidget(self.input_mode)
        self.input_mode.currentIndexChanged.connect(self.switch_input)
        add=QPushButton('Add font…');add.setToolTip('Load a font for Classic Writer only');add.clicked.connect(lambda:import_font(self));self.statusBar().addPermanentWidget(add)
        self.slider=QSlider(Qt.Horizontal);self.slider.setRange(40,400);self.slider.setValue(100);self.slider.setFixedWidth(108);self.slider.valueChanged.connect(self.set_zoom);self.statusBar().addPermanentWidget(self.slider)
        self.setStyleSheet(STYLE);self.install_doc(self.blank());self.ruler.hide();self.tabs.setCurrentIndex(0);self.keyboard=Keyboard(self)
        self.controls.ready()
        self.edit.currentCharFormatChanged.connect(lambda _:self.cursor_changed())
    def paint_format(self):
        c=self.edit.textCursor()
        if getattr(self,'brush_format',None) is None:
            self.brush_format=c.charFormat();self.statusBar().showMessage('Select destination text, then click Format Painter again.');return
        if c.hasSelection():c.setCharFormat(self.brush_format);self.brush_format=None;self.statusBar().clearMessage()
    def reading(self):
        active=not self.isFullScreen()
        self.findChild(QWidget,'top').setVisible(not active)
        self.edit.setReadOnly(active)
        if active:self.showFullScreen();self.statusBar().showMessage('Full Screen Reading    ·    Press Esc to return to editing')
        else:self.showNormal();self.statusBar().clearMessage()
    def keyPressEvent(self,event):
        if event.key()==Qt.Key_Escape and self.isFullScreen():self.reading();return
        super().keyPressEvent(event)
    def switch_window(self):
        wins=[w for w in QApplication.topLevelWidgets() if isinstance(w,Editor) and w.isVisible()]
        menu=QMenu(self)
        for win in wins:menu.addAction(win.windowTitle(),lambda win=win:(win.raise_(),win.activateWindow()))
        from PyQt5.QtGui import QCursor
        menu.exec_(QCursor.pos())
    def number_setting(self,key):
        if key=='zoom':
            val,ok=QInputDialog.getInt(self,'Zoom','Percent',self.zoom,40,400)
            if ok:self.set_zoom(val)
        elif key=='spacing':
            val,ok=QInputDialog.getItem(self,'Line Spacing','Line spacing',['1','1.15','1.5','2','2.5','3'],0,False)
            if ok:self.block_change(key,float(val)*100)
        else:
            val,ok=QInputDialog.getInt(self,'Paragraph','Increase indent by (pixels)' if key=='indent' else 'Space after (pixels)',12,-50 if key=='indent' else 0,100)
            if ok:self.block_change(key,val)
    def show_choices(self,raw,options,selected):
        self.choice_bar.setVisible(bool(options))
        if not options:return
        self.choice_label.setText(raw[:24]+'  →')
        for i,button in enumerate(self.choice_buttons):
            button.setVisible(i<len(options))
            if i<len(options):
                button.setText(f'{i+1}  {options[i]}');button.setChecked(i==selected)
    def populate_fonts(self):
        self.fonts.clear()
        favorites=['Times New Roman','Courier New','Kruti Dev 010','Classic Remington 010','Noto Serif Devanagari','Liberation Serif','Liberation Mono']
        families=QFontDatabase().families();self.fonts.addItems(favorites+[f for f in families if f not in favorites])
    def pick_family(self,family):
        if self.input_mode.currentIndex():self.input_mode.setCurrentIndex(0)
        self.edit.typing_family=family
        self.format('family',family)
        substitute={'Kruti Dev 010':'Classic Remington 010','Times New Roman':'Liberation Serif','Courier New':'Liberation Mono'}.get(family)
        if substitute and family not in QFontDatabase().families():
            self.statusBar().showMessage(f'{family} is displayed using {substitute} on this computer.',6000)
    def switch_input(self,index):
        if self.edit.mode=='English':self.latin_family=self.edit.currentFont().family()
        if index==0:
            fmt=self.edit.currentCharFormat();fmt.setFontFamily(getattr(self,'latin_family',self.base_font.family()))
            if not self.edit.textCursor().hasSelection():self.edit.setCurrentCharFormat(fmt)
        self.edit.reset_composition();self.edit.mode=['English','Hinglish','Remington'][index];self.edit.setFocus()
    def step_size(self,direction):
        steps=[8,9,10,11,12,14,16,18,20,22,24,26,28,36,48,72]
        size=self.edit.currentCharFormat().fontPointSize() or self.edit.document().defaultFont().pointSizeF()
        val=next((n for n in steps if n>size),min(300,size+10)) if direction>0 else next((n for n in reversed(steps) if n<size),max(1,size-1))
        self.font_size(str(val))
    def paper_dimensions(self):
        doc=self.edit.document();w,h=PAGES.get(doc.property('Size'),PAGES['A4'])
        if doc.property('Orientation')=='Landscape':w,h=h,w
        return (round(w/15),round(h/15))
    def blank(self):
        doc=QTextDocument();doc.setDefaultFont(QFont(QSettings('ClassicWriter','ClassicWriter').value('defaultFont','Liberation Serif'),QSettings('ClassicWriter','ClassicWriter').value('defaultSize',14,type=int)));return doc
    def install_doc(self,doc):
        self.people=[];self.record=0;self.brush_format=None;self.edit.typing_family=None
        self.controls.reset()
        doc.setParent(self.edit);old=self.edit.document();self.edit.setDocument(doc)
        if not sip.isdeleted(old) and old.parent() is self.edit:old.deleteLater()
        self.edit.reset_composition()
        self.margin=(doc.property('marginTwips') or 1440)/15;self.zoom=100;doc.setModified(False)
        doc.contentsChanged.connect(self.status);doc.modificationChanged.connect(self.status)
        doc.documentLayout().documentSizeChanged.connect(self.edit.fit_pages)
        if hasattr(self,'keyboard'):self.keyboard.reset_document()
        self.set_zoom(100);doc.setModified(False);self.base_font=QFont(doc.defaultFont());self.status();self.cursor_changed();self.edit.setFocus()
    def set_zoom(self,value):
        value=max(40,min(400,value));self.zoom=value
        self.slider.blockSignals(True);self.slider.setValue(value);self.slider.blockSignals(False)
        w,h=self.paper_dimensions();self.ruler.setFixedWidth(w)
        self.edit.set_paper(w,h,(self.edit.document().property('marginTwips') or 1440)/15)
        self.scroll.zoom(value);self.pct.setText(str(value)+'%')
    def cursor_changed(self):
        if not hasattr(self,'sizes'):return
        if hasattr(self,'context_indices'):
            table=self.edit.textCursor().currentTable() is not None;picture=self.current_image() is not None
            for i,visible in zip(self.context_indices,(table,table,picture)):
                if self.tabs.currentIndex()==i and not visible:self.tabs.setCurrentIndex(0)
                self.tabs.setTabVisible(i,visible)
        f=self.edit.currentFont();self.fonts.setCurrentText(f.family());self.sizes.setCurrentText(str(round(self.edit.currentCharFormat().fontPointSize() or self.edit.document().defaultFont().pointSizeF())))
        for n,v in [('Bold',f.bold()),('Italic',f.italic()),('Underline',f.underline()),('Strikeout',f.strikeOut())]:self.actions[n].setChecked(v)
        if hasattr(self,"controls"):self.controls.sync()
        if self.edit.hasFocus():
            self.scroll.follow(self.edit.cursorRect())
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
        self.edit.mergeCurrentCharFormat(f);self.edit.setFocus();self.cursor_changed()
    def toggle(self,n):
        f=QTextCharFormat();old=self.edit.currentFont()
        if n=='Bold':f.setFontWeight(QFont.Normal if old.bold() else QFont.Bold)
        elif n=='Italic':f.setFontItalic(not old.italic())
        elif n=='Underline':f.setFontUnderline(not old.underline())
        else:f.setFontStrikeOut(not old.strikeOut())
        self.edit.mergeCurrentCharFormat(f);self.edit.setFocus();self.cursor_changed()
    def font_size(self,s):
        try:v=float(s)
        except ValueError:return
        if 1<=v<=300:self.format('size',v)
    def color(self,bg):
        c=QColorDialog.getColor(QColor('yellow' if bg else 'black'),self)
        if c.isValid():self.format('background' if bg else 'foreground',c)
    def apply_style(self,size,bold):
        c=self.edit.textCursor();bf=c.blockFormat();bf.setHeadingLevel({18:1,16:2}.get(size,0));c.setBlockFormat(bf);c.select(QTextCursor.BlockUnderCursor);f=QTextCharFormat();f.setFontPointSize(size);f.setFontWeight(QFont.Bold if bold else QFont.Normal);c.mergeCharFormat(f);c.clearSelection();self.edit.setTextCursor(c);self.edit.mergeCurrentCharFormat(f);self.edit.setFocus();self.cursor_changed()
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
        if ok and s:self.last_search=s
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
        self.install_doc(doc);self.recent(path)
        if self.source:self.statusBar().showMessage('DOCX imported. Save creates a separate copy.',10000)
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
            copy=self.edit.document().clone();copy.setDefaultFont(self.base_font);copy_properties(self.edit.document(),copy);save(dest,copy)
        except Exception as e:QMessageBox.warning(self,'Save failed',str(e));return False
        self.path=dest;self.recent(dest);self.edit.document().setModified(False);self.status();return True
    def printer(self):
        from PyQt5.QtGui import QPageSize,QPageLayout
        from PyQt5.QtCore import QSizeF,QMarginsF
        p=QPrinter(QPrinter.HighResolution);d=self.edit.document()
        w,h=PAGES.get(d.property('Size'),PAGES['A4'])
        p.setPageSize(QPageSize(QSizeF(w/20,h/20),QPageSize.Point))
        p.setPageOrientation(QPageLayout.Landscape if d.property('Orientation')=='Landscape' else QPageLayout.Portrait)
        p.setFullPage(True)
        return p
    def print_doc(self):
        p=self.printer()
        if QPrintDialog(p,self).exec_()==QDialog.Accepted:self.edit.document().print_(p)
    def pdf(self):
        name,_=QFileDialog.getSaveFileName(self,'Export PDF','Document.pdf','PDF (*.pdf)')
        if name:
            p=self.printer();p.setOutputFormat(QPrinter.PdfFormat);p.setOutputFileName(name if name.lower().endswith('.pdf') else name+'.pdf');self.edit.document().print_(p)
    def closeEvent(self,event):
        if self.discard():
            QApplication.instance().removeEventFilter(self.keyboard)
            event.accept()
        else:event.ignore()

def main():
    app=QApplication(sys.argv);app.setStyle('Fusion');app.setApplicationName('Classic Writer')
    args=[a for a in sys.argv[1:] if a!='--'];windows=[]
    for name in args or [None]:
        window=Editor();windows.append(window);window.show()
        if name:window.load(Path(name))
    sys.exit(app.exec_())
if __name__=='__main__':main()
