"""CUPS through Qt Print Support. Print, preview and PDF share the same page renderer."""
import re,math,shutil
from pathlib import Path
from PyQt5.QtCore import Qt,QRectF,QSizeF,QTimer,QProcess,QTemporaryDir
from PyQt5.QtGui import (QPageSize,QPageLayout,QPainter,QFont,QColor,QTextCursor,
    QTextDocument,QTextOption,QTextFormat,QTextDocumentFragment)
from PyQt5.QtWidgets import (QDialog,QLabel,QGroupBox,QPushButton,QCheckBox,QRadioButton,
    QLineEdit,QComboBox,QSpinBox,QMessageBox,QFileDialog,QApplication,QFormLayout,
    QDialogButtonBox,QVBoxLayout,QHBoxLayout,QDoubleSpinBox)
from PyQt5.QtPrintSupport import QPrinter,QPrinterInfo,QPrintDialog,QPrintPreviewDialog
from office import BASE,Options,art,flag,settings
from files import PAGES,copy_properties

def paper_for(d):
    w,h=PAGES.get(d.property('Size'),PAGES['A4'])
    return QPageSize(QSizeF(w/20,h/20),QPageSize.Point)

def paper_list():
    return [QPageSize(i) for i in range(QPageSize.LastPageSize+1) if i!=QPageSize.Custom and QPageSize(i).isValid()]

def ranges(text,count):
    result=[]
    for part in text.split(','):
        m=re.fullmatch(r'\s*(\d{1,7})(?:\s*[-–]\s*(\d{1,7}))?\s*',part)
        if not m:raise ValueError('Use page numbers and ranges, such as 1, 3, 5–12.')
        a,b=int(m[1]),int(m[2] or m[1])
        if min(a,b)<1 or max(a,b)>count:raise ValueError(f'Enter a page between 1 and {count}.')
        if len(result)+abs(b-a)>100000:raise ValueError('Page range too long.')
        step=1 if b>=a else -1
        result.extend(range(a,b+step,step))
    return result

def prepare(w,mode='Document'):
    original=w.edit.document()
    if mode=='Document':d=original.clone()
    else:
        d=QTextDocument();d.setDefaultFont(original.defaultFont())
        if mode=='Selection':QTextCursor(d).insertFragment(w.edit.textCursor().selection())
        elif mode=='List of comments':d.setPlainText('\n\n'.join(x[3] for x in w.comments()) or 'No comments')
        else:d.setPlainText('\n'.join(k+'\t'+(original.property(k) or '') for k in ['Title','Author','Subject','Keywords']))
        copy_properties(original,d)
    d.setDocumentMargin(original.documentMargin());d.setPageSize(original.pageSize())
    opt=d.defaultTextOption();opt.setFlags(QTextOption.Flags(0));d.setDefaultTextOption(opt)
    if not flag('drawings',True):
        positions=[];block=d.begin()
        while block.isValid():
            it=block.begin()
            while not it.atEnd():
                f=it.fragment()
                if f.charFormat().isImageFormat():positions.append((f.position(),f.length()))
                it+=1
            block=block.next()
        c=QTextCursor(d)
        for start,length in reversed(positions):
            c.setPosition(start);c.setPosition(start+length,QTextCursor.KeepAnchor);c.removeSelectedText()
    if mode=='Document' and flag('propertiesPage'):
        c=QTextCursor(d);c.movePosition(QTextCursor.End);c.insertBlock()
        f=c.blockFormat();f.setPageBreakPolicy(QTextFormat.PageBreak_AlwaysBefore);c.setBlockFormat(f)
        c.insertText(prepare(w,'Document properties').toPlainText().replace(chr(10),chr(8232)))
    d.setProperty('paperColor',getattr(w.edit,'paperColor','#ffffff') if flag('background') else '#ffffff')
    d.documentLayout().documentSize()
    return d

def sheets(pages,n,copies=1,collate=True):
    groups=[pages[i:i+n] for i in range(0,len(pages),n)]
    if len(groups)*copies>100000:raise ValueError('Too many sheets in one job.')
    return groups*copies if collate else [g for g in groups for _ in range(copies)]

def render(printer,d,groups,n=1,fit=False):
    if not groups:raise ValueError('There are no pages in the selected range.')
    printer.setFullPage(True)
    painter=QPainter()
    if not painter.begin(printer):raise RuntimeError('Could not start printing. Check the printer or file location.')
    try:
        painter.setRenderHint(QPainter.TextAntialiasing)
        page=printer.pageLayout().fullRectPixels(printer.resolution())
        width,height=d.pageSize().width(),d.pageSize().height()
        cols,rows={1:(1,1),2:(1,2),4:(2,2),6:(2,3),8:(2,4),9:(3,3),16:(4,4)}[n]
        if page.width()>page.height():cols,rows=rows,cols
        cw,ch=page.width()/cols,page.height()/rows
        scale=min(cw/width,ch/height) if fit or n!=1 else printer.resolution()/96
        for si,group in enumerate(groups):
            if si and not printer.newPage():raise RuntimeError('Printer rejected the next sheet.')
            for i,number in enumerate(group):
                painter.save()
                x,y=(i%cols)*cw,(i//cols)*ch
                painter.setClipRect(QRectF(x,y,cw,ch))
                painter.translate(x+(cw-width*scale)/2,y+(ch-height*scale)/2)
                painter.scale(scale,scale)
                painter.fillRect(QRectF(0,0,width,height),QColor(d.property('paperColor') or 'white'))
                top=(number-1)*height
                painter.save();painter.translate(0,-top)
                d.drawContents(painter,QRectF(0,top,width,height));painter.restore()
                margin=d.documentMargin()
                font=QFont('Liberation Serif');font.setPixelSize(14);painter.setFont(font)
                footer=d.property('Footer') or ''
                if d.property('PageNumber'):footer+='  '+str(number)
                for pos,txt in [(margin*.45,d.property('Header')),(height-margin*.55,footer)]:
                    if txt:painter.drawText(QRectF(margin,pos-10,width-2*margin,22),Qt.AlignCenter,txt)
                painter.restore()
    finally:ok=painter.end()
    if not ok or printer.printerState()==QPrinter.Error:raise RuntimeError('Printing failed. Check the system print queue.')

def write_pdf(w,printer,d,groups,n=1,fit=False):
    name,_=QFileDialog.getSaveFileName(w,'Print to file','Document.pdf','PDF (*.pdf)')
    if not name:return False
    target=Path(name)
    if target.suffix.lower()!='.pdf':
        target=Path(name+'.pdf')
        if target.exists() and QMessageBox.question(w,'Replace file?',str(target)+' already exists. Replace it?')!=QMessageBox.Yes:return False
    from tempfile import TemporaryDirectory
    with TemporaryDirectory(dir=target.parent) as folder:
        temp=Path(folder)/'print.pdf'
        printer.setOutputFileName(str(temp))
        render(printer,d,groups,n,fit)
        if not temp.exists() or temp.stat().st_size<100:raise RuntimeError('Could not create PDF.')
        temp.replace(target)
    return True

def pdf_printer(w):
    p=QPrinter(QPrinter.HighResolution);p.setOutputFormat(QPrinter.PdfFormat)
    p.setPageSize(paper_for(w.edit.document()))
    p.setPageOrientation(QPageLayout.Landscape if w.edit.document().property('Orientation')=='Landscape' else QPageLayout.Portrait)
    p.setFullPage(True)
    return p
def export(w):
    try:
        d=prepare(w);write_pdf(w,pdf_printer(w),d,[[i+1] for i in range(d.pageCount())])
    except Exception as ex:QMessageBox.warning(w,'Export PDF',str(ex))
def preview(w):
    d=prepare(w);p=pdf_printer(w);dlg=QPrintPreviewDialog(p,w)
    def paint(printer):
        try:render(printer,d,[[i+1] for i in range(d.pageCount())],fit=True)
        except Exception as ex:QMessageBox.warning(dlg,'Print Preview',str(ex))
    dlg.paintRequested.connect(paint);dlg.resize(920,750);dlg.exec_()
def quick_print(w):
    dlg=PrintDialog(w)
    if not dlg.names or not QPrinterInfo.defaultPrinterName():dlg.exec_()
    else:dlg.submit()
    dlg.deleteLater()

class PrintDialog(QDialog):
    def __init__(self,w):
        super().__init__(w);self.w=w;self.setWindowTitle('Print');self.setStyleSheet(BASE)
        self.setFixedSize(728,475);self.device=None
        def box(title,x,y,width,height):
            g=QGroupBox(title,self);g.setGeometry(x,y,width,height);return g
        def item(parent,cls,text,x,y,width,height=26):
            c=cls(parent);c.setGeometry(x,y,width,height)
            if text:c.setText(text.replace("&","") if cls==QLabel else text)
            if cls==QPushButton:c.setAutoDefault(False)
            return c
        def combo(parent,values,x,y,width):
            c=item(parent,QComboBox,'',x,y,width);c.addItems(values);return c
        a=box('Printer',9,8,708,144)
        item(a,QLabel,'&Name:',14,22,70)
        self.name=combo(a,[],90,24,478)
        self.info=[]
        for i,label in enumerate(['Status','Type','Where','Comment']):
            item(a,QLabel,label+':',14,50+i*21,76,21)
            l=item(a,QLabel,'',90,50+i*21,478,21);l.setTextFormat(Qt.PlainText);self.info.append(l)
        self.props=item(a,QPushButton,'Properties',581,23,114,29);self.props.clicked.connect(self.properties)
        item(a,QPushButton,'&Find Printer…',581,57,114,29).clicked.connect(self.find)
        self.file=item(a,QCheckBox,'Print to &file',583,89,122,22)
        self.manual=item(a,QCheckBox,'Manual duplex',583,112,123,22)
        b=box('Page range',9,156,305,173)
        self.all=item(b,QRadioButton,'&All',15,21,95);self.all.setChecked(True)
        self.current=item(b,QRadioButton,'&Current page',15,45,137)
        self.selection=item(b,QRadioButton,'&Selection',162,45,125);self.selection.setEnabled(w.edit.textCursor().hasSelection())
        self.pages=item(b,QRadioButton,'Pa&ges:',15,71,78)
        self.entry=item(b,QLineEdit,'',94,72,198)
        self.entry.textEdited.connect(lambda *_:self.pages.setChecked(True))
        hint=item(b,QLabel,'Type page numbers and/or page ranges separated by commas counting from the start of the document. For example, type 1, 3, 5–12.',34,98,257,72)
        hint.setWordWrap(True)
        c=box('Copies',329,156,388,173)
        item(c,QLabel,'Number of &copies:',14,23,130)
        self.copies=item(c,QSpinBox,'',143,25,102);self.copies.setRange(1,999)
        diagram=item(c,QLabel,'',13,54,148,71);diagram.setPixmap(art('collate'))
        self.collate=item(c,QCheckBox,'C&ollate',200,78,138);self.collate.setChecked(True)
        item(self,QLabel,'Print &what:',9,332,80)
        self.what=combo(self,['Document','Document properties','List of comments'],87,334,227)
        item(self,QLabel,'P&rint:',9,364,72)
        self.parity=combo(self,['All pages in range','Odd pages','Even pages'],87,365,227)
        z=box('Zoom',329,334,388,89)
        item(z,QLabel,'Pages per sheet:',14,23,136)
        self.nup=combo(z,['1 page']+[str(i)+' pages' for i in [2,4,6,8,9,16]],151,24,224)
        item(z,QLabel,'Scale to paper size:',14,53,139)
        self.scale=combo(z,[],151,54,224);self.scale.setMaxVisibleItems(15)
        self.as_image=item(self,QCheckBox,'Print as &image',143,437,215,29)
        self.as_image.setToolTip('Flatten each sheet and send to the printer. Advanced driver settings use the queue defaults.')
        item(self,QPushButton,'&Options…',9,437,114,29).clicked.connect(lambda:Options(w).exec_())
        ok=item(self,QPushButton,'OK',477,437,114,29);ok.setDefault(True);ok.clicked.connect(self.submit)
        item(self,QPushButton,'Cancel',604,437,114,29).clicked.connect(self.reject)
        self.name.currentIndexChanged.connect(self.changed)
        self.file.toggled.connect(self.media)
        self.refresh()
        self.timer=QTimer(self);self.timer.timeout.connect(self.rescan);self.timer.start(6000)
    def rescan(self):
        if self.isVisible() and QApplication.activeModalWidget()==self and not self.name.view().isVisible():
            names=QPrinterInfo.availablePrinterNames()
            if sorted(names)!=sorted(self.names):
                old=self.name.currentText()
                tofile=self.file.isChecked()
                self.refresh(names)
                if tofile or old not in names:self.file.setChecked(True)
    def refresh(self,names=None):
        old=self.name.currentText()
        self.names=names if names is not None else QPrinterInfo.availablePrinterNames()
        self.name.blockSignals(True);self.name.clear();self.name.addItems(self.names or ['PDF • No system printer detected'])
        self.name.setCurrentText(old if old in self.names else QPrinterInfo.defaultPrinterName())
        self.name.blockSignals(False)
        self.file.blockSignals(True);self.file.setChecked(not self.names);self.file.setEnabled(bool(self.names));self.file.blockSignals(False)
        self.changed()
    def changed(self):
        self.device=None
        if self.names:
            info=QPrinterInfo.printerInfo(self.name.currentText())
            if not info.isNull():
                self.device=QPrinter(info,QPrinter.HighResolution)
                self.device.setPageOrientation(self.w.printer().pageLayout().orientation())
                media=info.supportedPageSizes()
                requested=paper_for(self.w.edit.document())
                same=next((s for s in media if s.isEquivalentTo(requested)),None)
                if same is not None:self.device.setPageSize(same)
                vals=[{0:'Ready',1:'Printing',2:'Aborted',3:'Error'}.get(info.state(),'Unknown'),info.makeAndModel(),info.location(),info.description()]
        if not self.device:vals=['Print to file available','PDF','Local file','Add a printer in system printer settings.']
        for l,t in zip(self.info,vals):l.setText(t);l.setToolTip(t)
        self.as_image.setChecked('epson' in (self.name.currentText()+' '+(vals[1] or '')).lower())
        self.media()
    def media(self):
        pdf=self.file.isChecked() or not self.device
        self.as_image.setEnabled(not pdf)
        self.manual.setEnabled(not pdf)
        if pdf:self.manual.setChecked(False)
        self.props.setEnabled(not pdf)
        self.scale.clear();self.scale.addItem('No Scaling')
        self.media_sizes=paper_list() if pdf else QPrinterInfo.printerInfo(self.name.currentText()).supportedPageSizes()
        for s in self.media_sizes:self.scale.addItem(s.name())
        self.scale.setToolTip('No Scaling uses the original dimensions. Choose a size to fit.')
    def properties(self):
        if not self.device:return
        dlg=QPrintDialog(self.device,self);dlg.setWindowTitle('Printer Properties')
        dlg.setOptions(QPrintDialog.PrintShowPageSize)
        for b in dlg.findChildren(QPushButton):
            if b.text().replace('&','').lower()=='print':b.setText('Apply')
        if dlg.exec_():
            if self.device.printerName()!=self.name.currentText():
                device=self.device;self.name.setCurrentText(device.printerName());self.device=device
            self.scale.setCurrentIndex(0)
    def find(self):
        self.refresh()
        if self.names:
            from PyQt5.QtWidgets import QMenu
            menu=QMenu(self)
            for name in self.names:
                menu.addAction(name,lambda checked=False,n=name:self.name.setCurrentText(n))
            menu.addSeparator()
            menu.addAction('Add a printer…',self.setup_printer)
            menu.exec_(self.name.mapToGlobal(self.name.rect().bottomLeft()))
        else:self.setup_printer()
    def setup_printer(self):
        if __import__('sys').platform=='win32':
            import os
            QProcess.startDetached(os.path.join(os.environ['SystemRoot'],'System32','control.exe'),['printers'])
            return
        for exe,args in [('system-config-printer',[]),('gnome-control-center',['printers']),('systemsettings',['kcm_printer_manager'])]:
            if shutil.which(exe) and QProcess.startDetached(exe,args):return
        QMessageBox.information(self,'Find Printer','Add your printer under Linux Settings → Printers. This list refreshes automatically.')
    def submit(self):
        try:
            mode='Selection' if self.selection.isChecked() else self.what.currentText()
            d=prepare(self.w,mode);count=d.pageCount()
            if self.pages.isChecked():pages=ranges(self.entry.text(),count)
            elif self.current.isChecked():
                current=1+int(self.w.edit.cursorRect().top()//d.pageSize().height())
                pages=[min(count,current)]
            else:pages=list(range(1,count+1))
            if self.parity.currentIndex():pages=[p for p in pages if p%2==2-self.parity.currentIndex()]
            if not pages:raise ValueError('No pages match this selection.')
            n=int(self.nup.currentText().split()[0]);copies=self.copies.value()
            groups=sheets(pages,n,copies,self.collate.isChecked())
            pdf=self.file.isChecked()
            p=pdf_printer(self.w) if pdf else self.device
            if not p or (not pdf and (not p.isValid() or p.outputFormat()!=QPrinter.NativeFormat)):
                raise ValueError('No valid printer. Use Find Printer or Print to file.')
            p.setDocName((self.w.path or self.w.source or Path('Document1')).name)
            p.setCopyCount(1);p.setPrintRange(QPrinter.AllPages);p.setPageOrder(QPrinter.FirstPageFirst)
            fit=self.scale.currentIndex()>0
            if fit:
                if not p.setPageSize(self.media_sizes[self.scale.currentIndex()-1]):raise ValueError('This printer rejected the selected paper size.')
            elif not pdf and n==1 and not p.pageLayout().pageSize().isEquivalentTo(paper_for(d)):
                reply=QMessageBox.question(self,'Paper size','The printer paper size differs from the document. Fit pages to '+p.pageLayout().pageSize().name()+'?',QMessageBox.Yes|QMessageBox.Cancel,QMessageBox.Cancel)
                if reply!=QMessageBox.Yes:return
                fit=True
            def send(batch):
                if self.as_image.isChecked():
                    from image_print import submit_images
                    if p.printerName()!=self.name.currentText():raise ValueError('Please select the printer again.')
                    QApplication.setOverrideCursor(Qt.WaitCursor)
                    try:receipt=submit_images(p,d,batch,n,fit,p.printerName())
                    finally:QApplication.restoreOverrideCursor()
                    self.w.statusBar().showMessage(receipt or 'Submitted to CUPS',15000)
                else:render(p,d,batch,n,fit)
            if pdf:
                if not write_pdf(self,p,d,groups,n,fit):return
            elif self.manual.isChecked():
                if copies!=1:raise ValueError('Use one copy at a time for manual duplex.')
                p.setDuplex(QPrinter.DuplexNone)
                fronts,backs=groups[::2],groups[1::2]
                send(fronts)
                if backs:
                    if len(fronts)>len(backs):backs.append([])
                    msg=QMessageBox(self);msg.setWindowTitle('Manual duplex')
                    msg.setText('Front sides submitted. Wait for printing to finish. Reload the stack to print the backs. Which front sheet feeds first?')
                    first=msg.addButton('First',QMessageBox.AcceptRole);last=msg.addButton('Last',QMessageBox.AcceptRole);msg.addButton(QMessageBox.Cancel);msg.exec_()
                    if msg.clickedButton() in (first,last):send(backs if msg.clickedButton()==first else backs[::-1])
            else:send(groups)
            self.accept()
        except Exception as ex:QMessageBox.warning(self,'Print',str(ex))
