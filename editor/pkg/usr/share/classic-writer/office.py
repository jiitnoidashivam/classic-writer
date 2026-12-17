"""Office button, personal settings and unsaved-document prompt."""
from pathlib import Path
from PyQt5.QtCore import Qt,QSettings,QSize,QPoint,QTimer,QEvent,QUrl
from PyQt5.QtGui import QPixmap,QIcon,QFont,QTextOption,QDesktopServices
from PyQt5.QtWidgets import (QApplication,QWidget,QDialog,QPushButton,QLabel,QFrame,
    QHBoxLayout,QVBoxLayout,QFormLayout,QStackedWidget,QDialogButtonBox,QScrollArea,
    QCheckBox,QSpinBox,QComboBox,QFontComboBox,QMessageBox,QLineEdit,QFileDialog)

BASE="""
QDialog {background:#f6f6f6}
QWidget {font:14px "Liberation Sans";color:#101010}
QWidget:disabled {color:#929292}
QPushButton {border:1px solid #aaa;border-radius:2px;background:white;padding:4px 10px;min-height:17px}
QPushButton:default,QPushButton:focus {border-color:#409ce3}
QPushButton:hover {background:#e1f0ff;border-color:#4599dc}
QComboBox,QLineEdit,QSpinBox {border:1px solid #aaa;background:white;min-height:23px;padding:0 3px}
QGroupBox {border:1px solid #aaa;margin-top:8px;padding-top:6px}
QGroupBox::title {subcontrol-origin:margin;left:6px;padding:0 3px}
"""
GOLD='background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #fffadc,stop:.48 #ffe8a5,stop:.5 #ffcf65,stop:1 #fff1a9);border:1px solid #e6a63e;'
def art(name):
    return QPixmap(str(Path(__file__).with_name('ribbon')/(name+'.png')))
def settings():
    return QSettings('ClassicWriter','ClassicWriter')
def flag(key,default=False):
    return settings().value(key,default,type=bool)
def recent(path=None):
    cfg=settings()
    pins=cfg.value('pins',[],type=list)
    items=cfg.value('recent',[],type=list)
    if path is not None and flag('history',True):
        item=str(Path(path).resolve())
        items=[item]+[p for p in items if p!=item]
        cfg.setValue('recent',items[:50])
    return list(dict.fromkeys(pins+items))[:max(len(pins),cfg.value('recentCount',17,type=int))] if flag('history',True) else []

def confirm(w):
    dlg=QDialog(w);dlg.setWindowTitle('Classic Writer');dlg.setStyleSheet(BASE)
    col=QVBoxLayout(dlg);col.setContentsMargins(14,13,20,9);col.setSpacing(15)
    row=QHBoxLayout();col.addLayout(row)
    icon=QLabel();icon.setPixmap(art('warning'));row.addWidget(icon)
    path=w.path or w.source
    label=QLabel('Do you want to save the changes to '+(path.name if path else 'Document1')+'?')
    label.setStyleSheet('font-size:13px');label.setTextFormat(Qt.PlainText);label.setWordWrap(True);label.setMinimumWidth(295)
    row.addWidget(label,1)
    buttons=QHBoxLayout();col.addLayout(buttons);buttons.addStretch()
    for i,name in enumerate(['&Yes','&No','Cancel']):
        b=QPushButton(name);buttons.addWidget(b);b.setFixedWidth(80)
        b.setDefault(i==0);b.setAutoDefault(False)
        b.clicked.connect(lambda _,v=(1,2,0)[i]:dlg.done(v))
    dlg.resize(380,113)
    return dlg

class OfficeMenu(QWidget):
    def __init__(self,w):
        super().__init__(w,Qt.Popup|Qt.FramelessWindowHint)
        self.w=w;self.setAttribute(Qt.WA_DeleteOnClose)
        self.setFixedSize(476,537);self.setObjectName('office')
        self.setAttribute(Qt.WA_StyledBackground)
        self.setStyleSheet('''#office{border:1px solid #7c9ac2;background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #e6f1fe,stop:.045 #acc7e9,stop:.96 #c6daf4,stop:.975 #edf6ff,stop:1 #abc6e9)}
        QWidget{color:#092863;font:14px "Liberation Sans"}
        QPushButton{text-align:left;border:1px solid transparent;border-radius:2px;padding:0 3px}
        QPushButton:hover,QPushButton:focus,QPushButton:checked{'''+GOLD+'''}''')
        for x,width,color in [(1,142,'#fafafa'),(143,328,'#e9ebef')]:
            f=QFrame(self);f.setGeometry(x,21,width,483);f.setStyleSheet('background:'+color+';border:1px solid #b0bdca')
        orb=QLabel(self);orb.setPixmap(art('menu').copy(0,32,49,18));orb.setGeometry(0,0,49,18)
        self.head=QLabel(self);self.head.setGeometry(146,23,320,23)
        self.head.setStyleSheet('font-weight:bold;border-bottom:1px solid #bec4ce;padding-left:4px')
        self.contents=QWidget(self);self.contents.setGeometry(145,48,324,452)
        self.items=[];self.left=[];self.section=None
        self.timer=QTimer(self);self.timer.setSingleShot(True);self.timer.timeout.connect(lambda:self.panel(self.next))
        self.sub={
          'Save As':[('Word Document…',lambda:w.save(True,'docx')),('PDF…',w.pdf),('Plain Text…',lambda:w.save(True,'txt'))],
          'Print':[('Print…',w.print_doc),('Quick Print',self.quick),('Print Preview',w.preview_print)],
          'Prepare':[('Properties',w.properties),('Word Count',w.actions['Word Count'].trigger)],
          'Send':[('Open mail draft with saved attachment…',self.draft)],
          'Publish':[('Export PDF…',w.pdf),('Save a document copy…',lambda:w.save(True))]}
        self.callbacks={'New':w.new,'Open':w.open_dialog,'Save':w.save,'Save As':lambda:w.save(True),'Print':w.print_doc,'Close':w.new}
        for i,name in enumerate(['New','Open','Save','Save As','Print','Prepare','Send','Publish','Close']):
            y=[21,74,127,180,235,288,341,394,449][i]
            b=QPushButton('   &'+name,self);b.setGeometry(3,y,138,52);b.setIcon(QIcon(art('menu').copy(8,y+32+7,38,38)))
            b.setIconSize(QSize(38,38));b.installEventFilter(self);b.setProperty('entry',name);b.setAccessibleName(name)
            b.clicked.connect(lambda _,n=name:self.choose(n));self.left.append(b)
            if name in self.sub:
                arrow=QPushButton('▸',b);arrow.setGeometry(112,0,25,52);arrow.setFocusPolicy(Qt.NoFocus)
                arrow.clicked.connect(lambda _,n=name:self.panel(n))
        for x,width,text,fn in [(257,115,'⚙  Word Options',lambda:Options(w).exec_()),(378,92,'✕  Exit Word',QApplication.closeAllWindows)]:
            b=QPushButton(text,self);b.setGeometry(x,507,width,27)
            b.setStyleSheet('QPushButton{text-align:center;border:1px solid #819bbd;background:#e6effa;font-size:13px} QPushButton:hover{'+GOLD+'}')
            b.clicked.connect(lambda _,f=fn:self.run(f))
        self.panel('Recent Documents')
    def eventFilter(self,obj,event):
        if event.type()==QEvent.Enter and obj.property('entry'):
            n=obj.property('entry');self.next=n if n in self.sub else 'Recent Documents';self.timer.start(240)
        return super().eventFilter(obj,event)
    def choose(self,n):
        if n in self.callbacks:self.run(self.callbacks[n])
        else:self.panel(n)
    def run(self,fn):
        self.timer.stop();self.hide();fn();self.close()
    def quick(self):
        from printing import quick_print
        quick_print(self.w)
    def draft(self):
        from PyQt5.QtCore import QProcess
        if not self.w.path and not self.w.source or self.w.edit.document().isModified():
            if not self.w.save():return
        if __import__('sys').platform=='win32':
            from windows_mail import draft
            if not draft((self.w.path or self.w.source).resolve()):
                QMessageBox.warning(self.w,'Send','No compatible Windows mail client found. Attach the saved document manually.')
            return
        if not QProcess.startDetached('xdg-email',['--attach',str((self.w.path or self.w.source).resolve())]):
            QMessageBox.warning(self.w,'Send','No compatible desktop email application found.')
    def pin(self,path):
        cfg=settings();pins=cfg.value('pins',[],type=list)
        if path in pins:pins.remove(path)
        else:pins.append(path)
        cfg.setValue('pins',pins);self.panel('Recent Documents',True)
    def panel(self,name,force=False):
        self.timer.stop()
        if not force and self.section==name:return
        self.section=name;self.head.setText(name)
        for b in self.items:b.hide();b.deleteLater()
        self.items=[]
        if name in self.sub:
            for i,(text,fn) in enumerate(self.sub[name]):
                b=QPushButton('    '+text,self.contents);b.setGeometry(1,54*i,320,53)
                b.clicked.connect(lambda _,f=fn:self.run(f));b.show();self.items.append(b)
        else:
            pins=settings().value('pins',[],type=list)
            for i,path in enumerate(recent()[:17]):
                b=QPushButton(self.contents);b.setGeometry(0,i*23,295,23)
                text=b.fontMetrics().elidedText(Path(path).name,Qt.ElideRight,256).replace('&','&&')
                b.setText(('&'+str(i+1)+'  ' if i<9 else '     ')+text);b.setToolTip(path)
                b.clicked.connect(lambda _,p=path:self.run(lambda:self.w.load(Path(p))))
                pin=QPushButton(self.contents);pin.setGeometry(295,i*23,28,23)
                if path in pins:pin.setText('◆')
                else:pin.setIcon(QIcon(art('pin')))
                pin.setToolTip('Unpin' if path in pins else 'Pin to list')
                pin.clicked.connect(lambda _,p=path:self.pin(p))
                self.items.extend([b,pin]);b.show();pin.show()
    def keyPressEvent(self,e):
        if e.key()==Qt.Key_Escape:self.close()
        elif e.key() in (Qt.Key_Return,Qt.Key_Enter) and isinstance(self.focusWidget(),QPushButton):self.focusWidget().click()
        elif e.key() in (Qt.Key_Up,Qt.Key_Down):self.focusNextPrevChild(e.key()==Qt.Key_Down)
        elif e.key()==Qt.Key_Right and self.focusWidget() in self.left:
            n=self.focusWidget().property('entry')
            if n in self.sub:self.panel(n);self.items[0].setFocus()
        elif e.key()==Qt.Key_Left:self.panel('Recent Documents');self.left[0].setFocus()
        else:super().keyPressEvent(e)
    def popup(self):
        pos=self.w.orb.mapToGlobal(QPoint(-3,26))
        area=self.w.screen().availableGeometry()
        self.move(max(area.left(),min(pos.x(),area.right()-476)),max(area.top(),min(pos.y(),area.bottom()-537)))
        self.show()

def apply_options(w):
    d=w.edit.document();opt=d.defaultTextOption()
    marks=QTextOption.ShowTabsAndSpaces|QTextOption.ShowLineAndParagraphSeparators
    flags=opt.flags() & ~marks
    if flag('spaces') or flag('allMarks'):flags|=QTextOption.ShowTabsAndSpaces
    if flag('paragraph') or flag('allMarks'):flags|=QTextOption.ShowLineAndParagraphSeparators
    opt.setFlags(flags);d.setDefaultTextOption(opt)
    w.edit.hide_highlights=not flag('highlight',True)
    w.edit.update_highlights()
    w.edit.tips=flag('tips',True);w.edit.gaps=flag('gaps',True);w.edit.viewport().update()
    w.proof_lang=settings().value('proof','en_US')
    w.edit.setAcceptRichText(flag('richPaste'))
    for btn in w.quick.buttons:btn.setVisible(flag('quick/'+btn.name,True))

class Options(QDialog):
    def __init__(self,w,index=1):
        super().__init__(w);self.w=w;self.setWindowTitle('Word Options');self.setStyleSheet(BASE)
        self.resize(1035,815);self.fields={}
        layout=QVBoxLayout(self);layout.setContentsMargins(9,8,8,8);layout.setSpacing(5)
        row=QHBoxLayout();layout.addLayout(row,1)
        side=QWidget();side.setFixedWidth(156);side.setObjectName('side')
        side.setStyleSheet('#side{background:white;border:1px solid #aaa} QPushButton{text-align:left;color:#092863;background:white;border:1px solid transparent} QPushButton:checked,QPushButton:hover{'+GOLD+'}')
        nav=QVBoxLayout(side);nav.setContentsMargins(3,3,3,3);nav.setSpacing(2)
        row.addWidget(side);self.stack=QStackedWidget();row.addWidget(self.stack,1)
        self.nav=[]
        names=['Popular','Display','Proofing','Save','Advanced','Customize','Trust Center','Resources']
        descriptions=['Personalize your copy of Classic Writer.','Change how document content is displayed on the screen and when printed.','Change how spelling is checked.','Customize how documents are saved.','Advanced editing options.','Customize the Quick Access Toolbar.','Privacy and document security.','Classic Writer 2.0']
        for i,name in enumerate(names):
            b=QPushButton(name);nav.addWidget(b);self.nav.append(b);b.setFixedHeight(31);b.setCheckable(True);b.setAutoExclusive(True);b.setAutoDefault(False)
            b.clicked.connect(lambda _,n=i:self.stack.setCurrentIndex(n))
            sc=QScrollArea();sc.setWidgetResizable(True);sc.setStyleSheet('QScrollArea{background:white;border:1px solid #aaa}')
            body=QWidget();body.setStyleSheet('QWidget{background:white}');sc.setWidget(body);self.stack.addWidget(sc)
            col=QVBoxLayout(body);col.setContentsMargins(14,2,14,15);col.setSpacing(5)
            header=QWidget();header.setObjectName('header')
            header.setStyleSheet('#header{background:qlineargradient(x1:0,y1:0,x2:.12,y2:1,stop:0 #84d3fb,stop:1 #fff)} QLabel{background:transparent;color:#092863;font-size:17px}')
            h=QHBoxLayout(header);icon=QLabel();icon.setPixmap(art('display'));h.addWidget(icon)
            title=QLabel(descriptions[i]);title.setWordWrap(True);h.addWidget(title,1);col.addWidget(header)
            def group(text):
                l=QLabel(text);l.setStyleSheet('background:#dfe9ee;color:#092863;font-weight:bold;padding:4px;border-bottom:1px solid #bec8cf');col.addWidget(l)
            def check(text,key=None,default=False,suffix=''):
                c=QCheckBox(text+suffix);c.setMinimumHeight(18)
                if key:
                    c.setChecked(flag(key,default));self.fields[key]=c
                else:c.setEnabled(False);c.setToolTip('Unavailable in this edition')
                col.addWidget(c)
            def field(label,key,widget):
                form=QFormLayout();form.addRow(label,widget);col.addLayout(form);self.fields[key]=widget
            if i==0:
                group('Defaults for new documents')
                font=QFontComboBox();font.setCurrentFont(w.blank().defaultFont());field('Default font', 'defaultFont',font)
                size=QSpinBox();size.setRange(1,300);size.setValue(w.blank().defaultFont().pointSize());field('Font size','defaultSize',size)
            elif i==1:
                group('Page display options')
                check('Show white space between pages in Print Layout view','gaps',True)
                check('Show highlighter marks','highlight',True)
                check('Show document tooltips on hover','tips',True)
                group('Always show these formatting marks on the screen')
                check('Tab characters                   →','spaces')
                check('Spaces                               ···','spacesLink')
                check('Paragraph marks                ¶','paragraph')
                for label in ['Hidden text                         a̲b̲c̲','Optional hyphens               ¬','Object anchors                   ⚓']:check(label)
                check('Show all formatting marks','allMarks')
                group('Printing options')
                check('Print drawings created in Word','drawings',True)
                check('Print background colors and images','background')
                check('Print document properties','propertiesPage')
                for label in ['Print hidden text','Update fields before printing','Update linked data before printing']:check(label)
                a,b=self.fields['spaces'],self.fields['spacesLink'];b.setChecked(a.isChecked())
                a.toggled.connect(b.setChecked);b.toggled.connect(a.setChecked)
                for item in (a,b):item.setToolTip('Qt displays tabs and spaces together.')
            elif i==2:
                group('Spelling');combo=QComboBox();combo.addItems(sorted(set(['en_US',getattr(w,'proof_lang','en_US')]+[p.stem for p in __import__('paths').dictionary_files('*.dic')])))
                combo.setCurrentText(getattr(w,'proof_lang','en_US'));field('Dictionary','proof',combo)
            elif i==3:
                group('Save documents');folder=QLineEdit(settings().value('folder',''));field('Default local file location','folder',folder)
                pick=QPushButton('Browse…');col.addWidget(pick);pick.clicked.connect(lambda _,f=folder:f.setText(QFileDialog.getExistingDirectory(self,'Default folder',f.text()) or f.text()))
            elif i==4:
                group('Editing options');check('Keep source formatting when pasting','richPaste')
                group('Display');count=QSpinBox();count.setRange(0,17);count.setValue(settings().value('recentCount',17,type=int));field('Number of recent documents','recentCount',count)
            elif i==5:
                group('Show on the Quick Access Toolbar')
                for item in w.quick.buttons:check(item.name,'quick/'+item.name,True)
            elif i==6:
                group('Privacy options');check('Keep a recent document list on this computer','history',True)
                check('Clear recent documents and pins when I click OK','clearHistory')
                col.addWidget(QLabel('Classic Writer does not execute embedded VBA macros.'))
            else:
                group('About');col.addWidget(QLabel('Classic Writer 2.0\nIndependent Qt document editor.'))
                helpbutton=QPushButton('Keyboard shortcuts');helpbutton.clicked.connect(w.keyboard.help);col.addWidget(helpbutton)
            col.addStretch()
        nav.addStretch();self.nav[index].click()
        buttons=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel)
        for b in buttons.buttons():b.setFixedWidth(100)
        buttons.accepted.connect(self.accept);buttons.rejected.connect(self.reject);layout.addWidget(buttons)
        screen=w.screen().availableGeometry();self.resize(min(1035,screen.width()-30),min(815,screen.height()-75))
    def accept(self):
        cfg=settings()
        for key,c in self.fields.items():
            if key=='clearHistory':
                if c.isChecked():cfg.remove('pins');cfg.remove('recent')
                continue
            if isinstance(c,QCheckBox):value=c.isChecked()
            elif isinstance(c,QSpinBox):value=c.value()
            elif isinstance(c,QLineEdit):value=c.text()
            else:value=c.currentText()
            cfg.setValue(key,value)
        cfg.sync();apply_options(self.w);super().accept()
