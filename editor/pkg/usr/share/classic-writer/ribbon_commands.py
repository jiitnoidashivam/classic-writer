"""Commands and live ribbon state for the Classic Writer 0.6 editor."""
import json
import re
from datetime import datetime
from PyQt5.QtCore import Qt,QTimer,QSignalBlocker,QSettings,QUrl
from PyQt5.QtGui import (QTextCursor,QTextCharFormat,QTextBlockFormat,QTextFormat,QTextDocument,
                         QFont,QColor,QTransform,QTextListFormat,QTextDocumentFragment)
from PyQt5.QtWidgets import (QApplication,QInputDialog,QMessageBox,QDialog,QFormLayout,
    QDialogButtonBox,QColorDialog,QMenu,QListWidget,QDockWidget,QTableWidget,QTableWidgetItem,
    QHeaderView,QTextEdit,QTextBrowser,QVBoxLayout,QComboBox,QDoubleSpinBox,QFileDialog)
from objects import add_image

class ExtraCommands:
    def register_commands(self,act):
        w,e=self.w,self.e
        self.windows=[]
        self.panes={}
        self.bookmarks={}
        self.marks={}
        self.ranges={}
        self.pending_sync=False
        for name,fn in {
            'Decrease Indent':lambda:w.block_change('indent',-48),
            'Increase Indent':lambda:w.block_change('indent',48),
            'Style Up':lambda:self.shift_gallery(-1),'Style Down':lambda:self.shift_gallery(1),
            'Page Setup':lambda:self.menu('Page Setup',[(n,w.actions[n].trigger) for n in ('Margins','Orientation','Size')]),
            'Footnotes':lambda:self.menu('Footnotes',[(n,w.actions[n].trigger) for n in ('Insert Footnote','Insert Endnote','Show Notes')]),
            'Chart':self.chart,'Citation Style':lambda:self.citation.showPopup(),
            'Split':self.split,'View Side by Side':self.side_by_side,
            'Reset Window Position':self.side_by_side,'Synchronous Scrolling':self.link_scroll,
            'Page Borders':self.page_border,'Watermark':self.watermark,
            'Line Numbers':self.line_numbers,
            'Sort':self.sort_text,'Select':self.select_menu,
            'Font':lambda:w.keyboard.font_dialog(),'Paragraph':self.paragraph,
            'Styles':lambda:w.keyboard.styles_pane(),'Clipboard':self.clipboard,
            'Paragraph Shading':self.shade,'Multilevel List':self.multilevel,
            'More Styles':self.gallery,'Change Styles':self.gallery,
            'Blank Page':self.blank_page,'Cover Page':self.cover,'Bookmark':self.bookmark,
            'Cross-reference':self.reference,'Quick Parts':self.parts,
            'Breaks':self.breaks,'Add Text':self.add_heading,
            'Update Table':lambda:self.generated('Contents',True),
            'Insert Table of Figures':lambda:self.generated('Figures'),
            'Update Figures':lambda:self.generated('Figures',True),
            'Next Footnote':lambda:self.notes(True),'Show Notes':lambda:self.notes(False),
            'Manage Sources':self.manage_sources,
            'Mark Entry':lambda:self.mark('Index'),'Insert Index':lambda:self.generated('Index'),
            'Update Index':lambda:self.generated('Index',True),
            'Mark Citation':lambda:self.mark('Authorities'),
            'Insert Table of Authorities':lambda:self.generated('Authorities'),
            'Update Authorities':lambda:self.generated('Authorities',True),
            'Start Mail Merge':self.start_merge,'Edit Recipient List':self.recipients,
            'Highlight Merge Fields':self.highlight_fields,'Find Recipient':self.find_recipient,
            'Auto Check for Errors':self.check_fields,
            'Greeting Line':lambda:self.merge_line(True),'Address Block':lambda:self.merge_line(False),
            'Reviewing Pane':self.review,'One Page':self.one_page,
            'Print Layout':self.print_layout,'Document Map':self.document_map,
            'Thumbnails':self.thumbnails,'Gridlines':self.gridlines,
            'New Window':self.new_window,'Arrange All':self.arrange,
            'Align':self.align,'Rotate':self.rotate,
            'Page Color':self.page_color,'Shapes':self.shapes,'Text Box':self.text_box,
            'Equation':self.equation,'Signature Line':self.signature,
            'WordArt':self.wordart,'Object':self.insert_file,
        }.items():act(name,fn)
        for name in ('No Spacing','Subtitle','Subtle Emphasis','Emphasis','Intense Emphasis','Strong'):
            act(name,lambda name=name:self.apply_style(name))
        for name in ('First Record','Previous Record','Next Record','Last Record'):
            act(name,lambda name=name:self.move_record(name))
        w.actions['Date & Time'].triggered.disconnect()
        w.actions['Date & Time'].triggered.connect(self.date_time)
        w.actions['Table of Contents'].triggered.disconnect()
        w.actions['Table of Contents'].triggered.connect(lambda:self.generated('Contents'))
        w.actions['Preview Results'].triggered.disconnect()
        w.actions['Preview Results'].triggered.connect(self.preview)
        for name in ('Select Recipients','New Comment','Delete','Insert Footnote','Insert Endnote','Ruler','Show/Hide ¶'):
            w.actions[name].triggered.connect(self.sync)
        for name in ('Left','Right','Center','Justify','Normal','Title','Heading 1','Heading 2'):
            w.actions[name].triggered.connect(self.sync)
    def ready(self):
        self.e.selectionChanged.connect(self.sync)
        self.e.textChanged.connect(self.defer)
        self.w.tabs.currentChanged.connect(self.sync)
        self.w.actions['Cut'].setEnabled(self.e.textCursor().hasSelection())
        self.w.actions['Copy'].setEnabled(self.e.textCursor().hasSelection())
        self.e.copyAvailable.connect(self.w.actions['Cut'].setEnabled)
        self.e.copyAvailable.connect(self.w.actions['Copy'].setEnabled)
        self.e.undoAvailable.connect(self.w.actions['Undo'].setEnabled)
        self.e.redoAvailable.connect(self.w.actions['Redo'].setEnabled)
        self.sync()
    def reset(self):
        for attr in ('watermark','page_border','line_numbers'):setattr(self.e,attr,None)
        self.e.paperColor='#ffffff';self.e.setStyleSheet('')
        self.bookmarks.clear()
        self.marks.clear()
        self.ranges.clear()
        self.e.setExtraSelections([])
        for pane in self.panes.values():pane.hide()
        self.w.actions['Undo'].setEnabled(False)
        self.w.actions['Redo'].setEnabled(False)
        self.style='Normal'
    def defer(self):
        if not self.pending_sync:
            self.pending_sync=True
            QTimer.singleShot(70,self.refresh)
    def refresh(self):
        self.pending_sync=False
        self.sync()
    def sync(self,*unused):
        w,e=self.w,self.e
        c=e.textCursor()
        fmt=c.blockFormat()
        for name,number in [('Left',fmt.leftMargin()/96),('Right',fmt.rightMargin()/96),('Before',fmt.topMargin()*.75),('After',fmt.bottomMargin()*.75)]:
            spin=self.spins[name]
            if not spin.hasFocus():
                with QSignalBlocker(spin):spin.setValue(number)
        self.style={1:'Heading 1',2:'Heading 2'}.get(fmt.headingLevel(),'Title' if e.currentCharFormat().fontPointSize()==26 else 'Normal')
        checks={'Left':Qt.AlignLeft,'Center':Qt.AlignHCenter,'Right':Qt.AlignRight,'Justify':Qt.AlignJustify}
        active={n for n,a in checks.items() if e.alignment()&a}
        active.update([self.style,'Print Layout'])
        if not w.ruler.isHidden():active.add('Ruler')
        if getattr(e,'grid',False):active.add('Gridlines')
        if c.currentList():active.add('Bullets' if c.currentList().format().style()<0 and c.currentList().format().style()>=-3 else 'Numbering')
        for name in (*checks,'Normal','Heading 1','Heading 2','Title','Ruler','Gridlines','Print Layout','Bullets','Numbering'):
            for btn in self.buttons[name]:
                checked=name in active
                if btn.selected!=checked:btn.selected=checked;btn.update()
        if w.tabs.currentIndex()==5:
            has=bool(w.comments())
            for n in ('Next','Previous','Delete'):w.actions[n].setEnabled(has)
        if w.tabs.currentIndex()==2:
            w.actions['Rotate'].setEnabled(w.current_image() is not None)
        if w.tabs.currentIndex()==4:
            count=len(w.people)
            with QSignalBlocker(self.record):
                self.record.setRange(1 if count else 0,count)
                self.record.setValue(w.record+1 if count else 0)
                self.record.setEnabled(bool(count))
            for name in ('Edit Recipient List','Highlight Merge Fields','Address Block','Greeting Line','Insert Merge Field','Preview Results','Auto Check for Errors','Finish & Merge','Find Recipient','First Record','Last Record','Next Record','Previous Record'):
                w.actions[name].setEnabled(bool(count))
        for name,key in [('Update Table','Contents'),('Update Figures','Figures'),('Update Index','Index'),('Update Authorities','Authorities')]:
            w.actions[name].setEnabled(key in self.ranges and self.ranges[key].hasSelection())
    def menu(self,title,items):
        menu=QMenu(self.w)
        for name,fn in items:menu.addAction(name,fn)
        btn=next((b for b in self.buttons.get(title,[]) if b.isVisible()),self.w.orb)
        menu.exec_(btn.mapToGlobal(btn.rect().bottomLeft()))
        menu.deleteLater()
    def choose(self,title,items,caption='Choose an item'):
        if not items:
            self.w.statusBar().showMessage('No entries available for '+title,4000)
            return
        val,ok=QInputDialog.getItem(self.w,title,caption,items,0,False)
        if ok:return val
    def select_menu(self):
        def select(unit):
            c=self.e.textCursor();c.select(unit);self.e.setTextCursor(c)
        self.menu('Select',[('Select All',self.e.selectAll),('Current Word',lambda:select(QTextCursor.WordUnderCursor)),('Current Paragraph',lambda:select(QTextCursor.BlockUnderCursor))])
    def clipboard(self):
        text=QApplication.clipboard().text()
        if not text:return
        if QMessageBox.question(self.w,'Clipboard',text[:300]+'\n\nPaste into the document?')==QMessageBox.Yes:self.e.paste()
    def margin(self,key,value):
        fmt=QTextBlockFormat()
        setter={'Left':fmt.setLeftMargin,'Right':fmt.setRightMargin,'Before':fmt.setTopMargin,'After':fmt.setBottomMargin}[key]
        setter(value*(96 if key in ('Left','Right') else 4/3))
        self.e.textCursor().mergeBlockFormat(fmt)
    def paragraph(self):
        dlg=QDialog(self.w);dlg.setWindowTitle('Paragraph')
        form=QFormLayout(dlg);boxes={}
        for k,spin in self.spins.items():
            box=QDoubleSpinBox();box.setRange(0,spin.maximum());box.setValue(spin.value());box.setSuffix(spin.suffix())
            form.addRow(k,box);boxes[k]=box
        buttons=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel)
        buttons.accepted.connect(dlg.accept);buttons.rejected.connect(dlg.reject);form.addRow(buttons)
        if dlg.exec_():
            c=self.e.textCursor();c.beginEditBlock()
            for k,b in boxes.items():self.margin(k,b.value())
            c.endEditBlock()
    def sort_text(self):
        c=self.e.textCursor()
        if not c.hasSelection():c.select(QTextCursor.Document)
        if c.hasComplexSelection() or c.currentTable():return
        direction=self.choose('Sort',['Ascending','Descending'],'Sort paragraphs')
        if not direction:return
        doc=c.document();first=doc.findBlock(c.selectionStart());last=doc.findBlock(max(c.selectionStart(),c.selectionEnd()-1))
        entries=[];block=first
        while block.isValid():
            cur=QTextCursor(block)
            if cur.currentTable():
                self.w.statusBar().showMessage('Select ordinary paragraphs outside tables.',4000);return
            cur.movePosition(QTextCursor.EndOfBlock,QTextCursor.KeepAnchor)
            entries.append((block.text().casefold(),cur.selection(),block.blockFormat()))
            if block==last:break
            block=block.next()
        c.setPosition(first.position());c.setPosition(last.position()+last.length()-1,QTextCursor.KeepAnchor)
        c.beginEditBlock();c.removeSelectedText()
        for i,(_,fragment,fmt) in enumerate(sorted(entries,key=lambda x:x[0],reverse=direction=='Descending')):
            if i:c.insertBlock(fmt)
            else:c.setBlockFormat(fmt)
            c.insertFragment(fragment)
        c.endEditBlock();self.e.setTextCursor(c)
    def multilevel(self):
        depth,ok=QInputDialog.getInt(self.w,'Multilevel List','List level',1,1,9)
        if ok:
            f=QTextListFormat();f.setIndent(depth)
            f.setStyle([QTextListFormat.ListDecimal,QTextListFormat.ListLowerAlpha,QTextListFormat.ListLowerRoman][(depth-1)%3])
            self.e.textCursor().createList(f)
    def shade(self):
        color=QColorDialog.getColor(parent=self.w)
        if color.isValid():
            fmt=QTextBlockFormat();fmt.setBackground(color);self.e.textCursor().mergeBlockFormat(fmt)
    def apply_style(self,name):
        if name=='No Spacing':
            self.w.apply_style(14,False);self.margin('Before',0);self.margin('After',0);self.w.block_change('spacing',100)
        elif name=='Subtitle':
            self.w.apply_style(16,False)
            f=QTextBlockFormat();f.setHeadingLevel(0);self.e.textCursor().mergeBlockFormat(f)
        else:
            c=self.e.textCursor()
            if not c.hasSelection():c.select(QTextCursor.WordUnderCursor)
            f=QTextCharFormat()
            if name=='Strong':f.setFontWeight(QFont.Bold)
            else:f.setFontItalic(True)
            if name in ('Subtle Emphasis','Intense Emphasis'):f.setForeground(QColor('#666666' if name=='Subtle Emphasis' else '#365f91'))
            c.mergeCharFormat(f)
    def gallery(self):
        self.menu('More Styles',[(name,self.w.actions[name].trigger) for name in ['Normal','No Spacing','Heading 1','Heading 2','Title','Subtitle','Emphasis','Strong']]+[('Styles pane',lambda:self.w.keyboard.styles_pane())])
    def blank_page(self):
        c=self.e.textCursor();c.beginEditBlock()
        self.w.page_break();blank=self.e.textCursor()
        if not blank.atEnd():self.w.page_break()
        c.endEditBlock();self.e.setTextCursor(blank)
    def cover(self):
        title,ok=QInputDialog.getText(self.w,'Cover Page','Document title')
        if not ok or not title:return
        c=QTextCursor(self.e.document());c.beginEditBlock()
        f=QTextCharFormat();f.setFontPointSize(30);f.setForeground(QColor('#365f91'))
        c.insertText(title,f);c.insertBlock()
        fmt=QTextBlockFormat();fmt.setPageBreakPolicy(QTextFormat.PageBreak_AlwaysBefore);c.mergeBlockFormat(fmt)
        c.endEditBlock();self.e.setTextCursor(c)
    def breaks(self):
        self.menu('Breaks',[('Page',self.w.page_break),('Line',self.w.actions['Line Break'].trigger)])
    def bookmark(self):
        selected=self.choose('Bookmark',['Add bookmark…']+list(self.bookmarks))
        if selected=='Add bookmark…':
            name,ok=QInputDialog.getText(self.w,'Bookmark','Name for this session')
            if ok and name.strip():self.bookmarks[name.strip()]=self.e.textCursor()
        elif selected:self.e.setTextCursor(self.bookmarks[selected])
    def reference(self):
        options=[v for level,v in self.w.heading_list()]+[c.selectedText() or k for k,c in self.bookmarks.items()]+self.captions()
        text=self.choose('Cross-reference',options,'Insert a text copy')
        if text:self.e.insertPlainText(text)
    def parts(self):
        self.menu('Quick Parts',[('Save Selection as AutoText',self.w.keyboard.save_autotext),('Expand AutoText at Cursor',self.w.keyboard.autotext)])
    def date_time(self):
        now=datetime.now()
        value=self.choose('Date & Time',[now.strftime(x) for x in ['%Y-%m-%d','%d/%m/%Y','%d %B %Y','%A, %d %B %Y','%H:%M','%I:%M %p','%d/%m/%Y %H:%M']])
        if value:self.e.insertPlainText(value)
    def add_heading(self):
        choice=self.choose('Add Text',['Do not show in table of contents','Level 1','Level 2','Level 3'])
        if choice:
            f=QTextBlockFormat();f.setHeadingLevel(int(choice[-1]) if choice[-1].isdigit() else 0)
            self.e.textCursor().mergeBlockFormat(f)
    def captions(self):
        return re.findall(r'^(?:Figure|Table|Equation) \d+\..*',self.e.toPlainText(),re.M)
    def mark(self,key):
        c=self.e.textCursor()
        if not c.hasSelection():c.select(QTextCursor.WordUnderCursor)
        value,ok=QInputDialog.getText(self.w,'Mark '+key,'Entry for this session',text=c.selectedText())
        if ok and value:self.marks.setdefault(key,[]).append((value,c))
    def generated(self,key,update=False):
        if key=='Contents':lines=['    '*(n-1)+t for n,t in self.w.heading_list()]
        elif key=='Figures':lines=self.captions()
        else:
            height=self.e.page.height()
            lines=sorted({t+'    '+str(1+int(self.e.cursorRect(c).y()/height)) for t,c in self.marks.get(key,[])})
        if not lines:
            QMessageBox.information(self.w,key,'Add headings, captions or marked entries first.');return
        c=QTextCursor(self.ranges[key]) if update else self.e.textCursor()
        if update and c.selectedText()!=self.generated_text.get(key):
            QMessageBox.information(self.w,key,'The generated text was edited. Insert a fresh table at the cursor.');return
        c.beginEditBlock();start=c.selectionStart()
        c.insertText(key+'\n'+'\n'.join(lines)+'\n')
        end=c.position();c.setPosition(start);c.setPosition(end,QTextCursor.KeepAnchor)
        f=QTextBlockFormat();f.setHeadingLevel(0);c.mergeBlockFormat(f)
        c.endEditBlock()
        self.ranges[key]=QTextCursor(c)
        if not hasattr(self,'generated_text'):self.generated_text={}
        self.generated_text[key]=c.selectedText()
        c.clearSelection();self.e.setTextCursor(c);self.sync()
    def notes(self,jump):
        block=self.e.document().begin();entries=[]
        while block.isValid():
            it=block.begin()
            while not it.atEnd():
                frag=it.fragment();it+=1;fmt=frag.charFormat()
                kind=fmt.property(QTextFormat.UserProperty+3)
                if kind and (not jump or kind=='footnote'):entries.append((frag.position(),kind,fmt.property(QTextFormat.UserProperty+4)))
            block=block.next()
        if not entries:self.w.statusBar().showMessage('No matching notes.',4000);return
        if jump:
            c=self.e.textCursor();pos=next((p for p,_,_ in entries if p>c.position()),entries[0][0]);c.setPosition(pos);self.e.setTextCursor(c)
        else:QMessageBox.information(self.w,'Notes','\n'.join(f'{kind} • {text}' for _,kind,text in entries))
    def edit_rows(self,title,headers,data):
        dlg=QDialog(self.w);dlg.setWindowTitle(title);layout=QVBoxLayout(dlg)
        table=QTableWidget(len(data),len(headers));table.setHorizontalHeaderLabels(headers)
        for i,row in enumerate(data):
            for j,v in enumerate(row):table.setItem(i,j,QTableWidgetItem(v))
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(table);buttons=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel)
        buttons.addButton('Add row',QDialogButtonBox.ActionRole).clicked.connect(lambda:table.insertRow(table.rowCount()))
        buttons.addButton('Remove row',QDialogButtonBox.ActionRole).clicked.connect(lambda:table.removeRow(table.currentRow()) if table.currentRow()>=0 else None)
        buttons.accepted.connect(dlg.accept);buttons.rejected.connect(dlg.reject);layout.addWidget(buttons);dlg.resize(660,390)
        if dlg.exec_():
            return [[table.item(i,j).text() if table.item(i,j) else '' for j in range(len(headers))] for i in range(table.rowCount())]
    def manage_sources(self):
        rows=self.edit_rows('Manage Sources',['Author','Year','Title'],self.w.sources())
        if rows is not None:
            self.e.document().setProperty('sources',json.dumps([row for row in rows if any(row)]));self.e.document().setModified(True)
    def start_merge(self):
        self.menu('Start Mail Merge',[('Letters from CSV…',self.w.load_recipients),('End merge session',self.end_merge)])
        self.sync()
    def end_merge(self):
        self.w.people=[];self.w.record=0;self.e.setExtraSelections([]);self.sync()
    def recipients(self):
        if not self.w.people:return
        keys=list(self.w.people[0])
        rows=self.edit_rows('Edit Recipient List',keys,[list(row.values()) for row in self.w.people])
        if rows is not None:
            self.w.people=[dict(zip(keys,row)) for row in rows if any(row)]
            self.w.record=0;self.sync()
    def move_record(self,name):
        w=self.w
        if not w.people:return
        target={'First Record':0,'Previous Record':w.record-1,'Next Record':w.record+1,'Last Record':len(w.people)-1}[name]
        w.record=max(0,min(target,len(w.people)-1));self.sync()
    def preview(self):
        w=self.w
        if not w.have_people():return
        doc=w.merged(w.people[w.record]);dlg=QDialog(w);dlg.setWindowTitle(f'Preview Results • {w.record+1} / {len(w.people)}')
        view=QTextBrowser();view.setDocument(doc);QVBoxLayout(dlg).addWidget(view);dlg.resize(680,500);dlg.exec_()
    def find_recipient(self):
        query,ok=QInputDialog.getText(self.w,'Find Recipient','Search all fields')
        if ok:
            for i,row in enumerate(self.w.people):
                if any(query.casefold() in v.casefold() for v in row.values()):
                    self.w.record=i;self.sync();return
            self.w.statusBar().showMessage('Recipient not found.',4000)
    def check_fields(self):
        if not self.w.people:return
        fields=set(re.findall('«([^»]+)»',self.e.toPlainText()))
        missing=fields-set(self.w.people[0])
        QMessageBox.information(self.w,'Merge fields','Unknown fields: '+', '.join(sorted(missing)) if missing else f'{len(fields)} matched fields, {len(self.w.people)} recipients.')
    def highlight_fields(self):
        from PyQt5.QtCore import QRegularExpression
        if self.e.extraSelections():self.e.setExtraSelections([]);return
        items=[];c=QTextCursor(self.e.document())
        while True:
            c=self.e.document().find(QRegularExpression('«[^»]+»'),c)
            if c.isNull():break
            s=QTextEdit.ExtraSelection();s.cursor=c;s.format.setBackground(QColor('#fff2a8'));items.append(s)
        self.e.setExtraSelections(items)
    def merge_line(self,greeting):
        if not self.w.people:return
        fields=list(self.w.people[0])
        name=self.choose('Greeting Line' if greeting else 'Address Block',fields,'Name field')
        if not name:return
        if greeting:self.e.insertPlainText('Dear «'+name+'»,')
        else:
            address=self.choose('Address Block',fields,'Address field')
            if address:self.e.insertPlainText('«'+name+'»\n«'+address+'»')
    def pane(self,name,entries):
        if name in self.panes and self.panes[name].isVisible():
            self.panes[name].hide();return
        if not entries:
            self.w.statusBar().showMessage('No entries for '+name+'.',4000);return
        if name not in self.panes:
            dock=QDockWidget(name,self.w);self.panes[name]=dock
            self.w.addDockWidget(Qt.LeftDockWidgetArea,dock)
        dock=self.panes[name];items=QListWidget();dock.setWidget(items)
        for text,c in entries:items.addItem(text)
        def jump(item):
            self.e.setTextCursor(entries[items.row(item)][1]);self.e.setFocus()
        items.itemClicked.connect(jump);items.itemActivated.connect(jump)
        dock.show()
    def review(self):
        entries=[]
        for _,pos,length,text in self.w.comments():
            c=self.e.textCursor();c.setPosition(pos);c.setPosition(pos+length,QTextCursor.KeepAnchor)
            entries.append((text,c))
        self.pane('Reviewing Pane',entries)
    def document_map(self):
        b=self.e.document().begin();entries=[]
        while b.isValid():
            n=b.blockFormat().headingLevel()
            if n:entries.append(('   '*(n-1)+b.text(),QTextCursor(b)))
            b=b.next()
        self.pane('Document Map',entries)
    def thumbnails(self):
        from PyQt5.QtCore import QSize
        from PyQt5.QtGui import QPixmap,QIcon,QPainter
        name='Thumbnails'
        if name in self.panes and self.panes[name].isVisible():self.panes[name].hide();return
        w,h=self.w.paper_dimensions();doc=self.e.document()
        entries=[(f'Page {i+1}',self.w.keyboard.at_y(i*h+doc.documentMargin()+1)) for i in range(doc.pageCount())]
        self.pane(name,entries);items=self.panes[name].widget();items.setIconSize(QSize(94,134))
        for i in range(min(80,len(entries))):
            img=QPixmap(94,round(94*h/w));img.fill(Qt.white);p=QPainter(img);p.scale(94/w,94/w);p.translate(0,-i*h)
            from PyQt5.QtCore import QRectF
            doc.drawContents(p,QRectF(0,i*h,w,h));p.end();items.item(i).setIcon(QIcon(img))
    def one_page(self):
        view=self.w.scroll.viewport();width,height=self.w.paper_dimensions()
        self.w.set_zoom(int(100*min((view.width()-42)/width,(view.height()-45)/height)/self.w.scroll.BASE_SCALE))
    def print_layout(self):
        if self.w.isFullScreen():self.w.reading()
        self.e.setFocus();self.w.scroll.follow(self.e.cursorRect())
    def gridlines(self):
        self.e.grid=not getattr(self.e,'grid',False);self.e.viewport().update();self.sync()
    def new_window(self):
        win=type(self.w)()
        self.windows.append(win)
        from files import copy_properties
        doc=self.e.document().clone();copy_properties(self.e.document(),doc)
        win.install_doc(doc);win.source=self.w.path or self.w.source
        win.setAttribute(Qt.WA_DeleteOnClose)
        win.destroyed.connect(lambda *_:self.windows.remove(win) if win in self.windows else None)
        win.show();win.statusBar().showMessage('Independent copy of the document',5000)
    def arrange(self):
        wins=[x for x in QApplication.topLevelWidgets() if isinstance(x,type(self.w)) and x.isVisible()]
        area=self.w.screen().availableGeometry()
        for i,win in enumerate(wins):
            height=area.height()//len(wins);win.showNormal();win.setGeometry(area.x(),area.y()+i*height,area.width(),height)
    def align(self):
        self.menu('Align',[(n,self.w.actions[n].trigger) for n in ('Left','Center','Right','Justify')])
    def rotate(self):
        c=self.w.current_image()
        if not c:return
        fmt=c.charFormat().toImageFormat();img=self.e.document().resource(QTextDocument.ImageResource,QUrl(fmt.name()))
        if img is None:return
        angle=self.choose('Rotate',['90° clockwise','90° counterclockwise','180°'])
        if not angle:return
        deg={'90° clockwise':90,'90° counterclockwise':-90,'180°':180}[angle]
        rotated=img.transformed(QTransform().rotate(deg))
        a,b=fmt.width(),fmt.height()
        add_image(c,rotated,b if deg!=180 else a,a if deg!=180 else b)
    def page_color(self):
        color=QColorDialog.getColor(parent=self.w,title='Page color for this view')
        if color.isValid():self.e.paperColor=color.name();self.e.setStyleSheet('QTextEdit#sheet {background:'+color.name()+';}')
    def shapes(self):
        from PyQt5.QtGui import QImage,QPainter,QPen
        shape=self.choose('Shapes',['Rectangle','Ellipse','Line','Triangle'])
        if not shape:return
        img=QImage(240,150,QImage.Format_ARGB32);img.fill(Qt.transparent);p=QPainter(img)
        p.setRenderHint(QPainter.Antialiasing);p.setPen(QPen(QColor('#385d8a'),3));p.setBrush(QColor('#8db4e2'))
        if shape=='Rectangle':p.drawRect(3,3,234,144)
        elif shape=='Ellipse':p.drawEllipse(3,3,234,144)
        elif shape=='Line':p.drawLine(3,3,237,147)
        else:
            from PyQt5.QtCore import QPoint
            from PyQt5.QtGui import QPolygon
            p.drawPolygon(QPolygon([QPoint(120,3),QPoint(237,147),QPoint(3,147)]))
        p.end();add_image(self.e.textCursor(),img,180,112.5)
    def text_box(self):
        from objects import table_format
        c=self.e.textCursor();table=c.insertTable(1,1,table_format());self.e.setTextCursor(table.firstCursorPosition())
    def equation(self):
        v=self.choose('Equation',['πr²','a² + b² = c²','x = (−b ± √(b² − 4ac)) / 2a','∑','∫','√','∞','≈','≠','≤','≥'],'Insert as Unicode text')
        if v:self.e.insertPlainText(v)
    def signature(self):
        name,ok=QInputDialog.getText(self.w,'Signature Line','Printed name')
        if ok:self.e.insertPlainText('\n_______________________\n'+name+'\n')
    def wordart(self):
        text,ok=QInputDialog.getText(self.w,'WordArt','Styled text')
        if ok and text:
            fmt=QTextCharFormat();fmt.setFontPointSize(30);fmt.setForeground(QColor('#4f81bd'));fmt.setFontItalic(True);fmt.setFontWeight(QFont.Bold)
            self.e.textCursor().insertText(text,fmt)
    def insert_file(self):
        from files import read_docx
        from pathlib import Path
        name,_=QFileDialog.getOpenFileName(self.w,'Insert Text from File','','Documents (*.docx *.txt)')
        if not name:return
        try:
            path=Path(name);doc=self.w.blank()
            if path.suffix.lower()=='.docx':read_docx(path,doc)
            else:doc.setPlainText(path.read_text(encoding='utf-8-sig'))
            self.e.textCursor().insertFragment(QTextDocumentFragment(doc))
        except Exception as err:QMessageBox.warning(self.w,'Insert file',str(err))

    def shift_gallery(self,direction):
        panel=self.panels[0]
        panel.offset+=direction
        panel.layout_gallery()
    def dropdown(self,name):
        if name=='Paste':
            items=[('Keep source formatting',self.e.paste),('Keep text only',lambda:self.e.insertPlainText(QApplication.clipboard().text()))]
        elif name=='Underline':
            def underline(style):
                fmt=QTextCharFormat()
                fmt.setUnderlineStyle(style)
                self.e.mergeCurrentCharFormat(fmt)
            items=[(label,lambda checked=False,v=v:underline(v)) for label,v in [
                ('Single',QTextCharFormat.SingleUnderline),('Dotted',QTextCharFormat.DotLine),
                ('Dashed',QTextCharFormat.DashUnderline),('Wave',QTextCharFormat.WaveUnderline),('None',QTextCharFormat.NoUnderline)]]
        else:
            def make_list(style):
                self.e.textCursor().createList(style)
            options=['Disc','Circle','Square'] if name=='Bullets' else ['Decimal','LowerAlpha','UpperAlpha','LowerRoman','UpperRoman']
            items=[(label,lambda checked=False,v=label:make_list(getattr(QTextListFormat,'List'+v))) for label in options]
        self.menu(name,items)
    def chart(self):
        from PyQt5.QtGui import QImage,QPainter
        rows=self.edit_rows('Insert column chart as picture',['Category','Value'],[['A','5'],['B','12'],['C','8']])
        if not rows:return
        try:
            values=[float(v) for _,v in rows]
            if len(rows)>12 or not all(0<=v<=1e12 for v in values) or not max(values):raise ValueError
        except ValueError:
            QMessageBox.warning(self.w,'Chart','Enter up to 12 non-negative values below 1 trillion, with at least one positive value.')
            return
        img=QImage(960,540,QImage.Format_RGB32);img.fill(Qt.white)
        p=QPainter(img);p.setFont(QFont('Sans',13))
        step=900/len(rows)
        for i,((label,_),val) in enumerate(zip(rows,values)):
            x=int(30+step*i);height=round(415*(val/max(values)))
            p.fillRect(x+int(.16*step),478-height,int(.68*step),height,QColor('#4f81bd'))
            p.drawText(x,444-height,int(step),32,Qt.AlignCenter,str(val))
            p.drawText(x,485,int(step),40,Qt.AlignCenter,label)
        p.drawLine(30,478,930,478);p.end()
        add_image(self.e.textCursor(),img,480,270)
    def split(self):
        from PyQt5.QtWidgets import QGraphicsView
        if not hasattr(self,'second'):
            dock=QDockWidget('Split',self.w)
            view=QGraphicsView(self.w.scroll.scene(),dock)
            view.setBackgroundBrush(QColor('#86a9d2'))
            view.setAlignment(Qt.AlignHCenter|Qt.AlignTop)
            view.setMinimumHeight(150)
            self.w.slider.valueChanged.connect(lambda *_:view.setTransform(self.w.scroll.transform()))
            dock.setWidget(view)
            self.w.addDockWidget(Qt.BottomDockWidgetArea,dock)
            self.second=dock
        elif self.second.isVisible():
            self.second.hide();return
        self.second.widget().setTransform(self.w.scroll.transform())
        self.second.show()
    def side_by_side(self):
        wins=[x for x in QApplication.topLevelWidgets() if isinstance(x,type(self.w)) and x!=self.w and x.isVisible()]
        if not wins:
            QMessageBox.information(self.w,'Side by Side','Open another document window first.');return
        area=self.w.screen().availableGeometry()
        width=area.width()//2
        for i,win in enumerate([self.w,wins[0]]):
            win.showNormal();win.setGeometry(area.x()+i*width,area.y(),width,area.height())
        self.partner=wins[0]
    def link_scroll(self):
        if getattr(self,'links',None):
            from PyQt5.QtCore import QObject
            for connection in self.links:QObject.disconnect(connection)
            self.links=[]
            self.w.statusBar().showMessage('Scrolling independently',3000)
            return
        if getattr(self,'partner',None) not in QApplication.topLevelWidgets():self.side_by_side()
        if getattr(self,'partner',None) not in QApplication.topLevelWidgets():return
        a,b=[win.scroll.verticalScrollBar() for win in [self.w,self.partner]]
        self.links=[a.valueChanged.connect(b.setValue),b.valueChanged.connect(a.setValue)]
        self.w.statusBar().showMessage('Synchronous scrolling enabled',3000)
    def page_border(self):
        value=self.choose('Page Borders (display only)',['None','Black','Blue','Gray'])
        if value:self.e.page_border=None if value=='None' else value;self.e.viewport().update()
    def watermark(self):
        value,ok=QInputDialog.getText(self.w,'Watermark (display only)','Text (leave blank to remove)',text=getattr(self.e,'watermark','') or '')
        if ok:self.e.watermark=value;self.e.viewport().update()
    def line_numbers(self):
        self.e.line_numbers=not getattr(self.e,'line_numbers',False)
        self.e.viewport().update()
