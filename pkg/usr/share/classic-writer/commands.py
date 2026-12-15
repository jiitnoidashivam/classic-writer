"""Native editing, reference and mail merge commands."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
from PyQt5.QtCore import Qt,QSettings
from PyQt5.QtGui import QImage,QTextCursor,QTextFormat,QTextCharFormat,QTextBlockFormat,QTextDocument,QTextOption
from PyQt5.QtWidgets import QFileDialog,QInputDialog,QMessageBox,QDialog,QVBoxLayout,QDialogButtonBox,QTextBrowser
from PyQt5.QtPrintSupport import QPrintPreviewDialog
from objects import add_image,table_format
from files import save,copy_properties

class Commands:
    def insert_table(self):
        rows,ok=QInputDialog.getInt(self,'Insert Table','Rows',3,1,100)
        if not ok:return
        cols,ok=QInputDialog.getInt(self,'Insert Table','Columns',3,1,30)
        if ok:
            c=self.edit.textCursor();table=c.insertTable(rows,cols,table_format());self.edit.setTextCursor(table.firstCursorPosition())
    def picture(self):
        path,_=QFileDialog.getOpenFileName(self,'Insert Picture','','Pictures (*.png *.jpg *.jpeg *.bmp)')
        if path:
            img=QImage(path)
            if img.isNull():QMessageBox.warning(self,'Picture','Could not read this picture.');return
            width=min(img.width(),490);add_image(self.edit.textCursor(),img,width,width*img.height()/img.width())
    def page_break(self):
        c=self.edit.textCursor();c.insertBlock();bf=c.blockFormat();bf.setPageBreakPolicy(QTextFormat.PageBreak_AlwaysBefore);c.setBlockFormat(bf);self.edit.setTextCursor(c)
    def block_change(self,key,value):
        c=self.edit.textCursor();f=QTextBlockFormat()
        if key=='indent':f.setLeftMargin(max(0,c.blockFormat().leftMargin()+value))
        elif key=='spacing':f.setLineHeight(value,QTextBlockFormat.ProportionalHeight)
        elif key=='after':f.setBottomMargin(value)
        c.mergeBlockFormat(f)
    def change_case(self):
        c=self.edit.textCursor()
        if not c.hasSelection():c.select(QTextCursor.WordUnderCursor)
        t=c.selectedText()
        if t:c.insertText(t.lower() if t.isupper() else t.title() if t.islower() else t.upper())
    def baseline(self,up):
        f=QTextCharFormat();kind=QTextCharFormat.AlignSuperScript if up else QTextCharFormat.AlignSubScript
        f.setVerticalAlignment(QTextCharFormat.AlignNormal if self.edit.currentCharFormat().verticalAlignment()==kind else kind);self.edit.mergeCurrentCharFormat(f)
    def show_marks(self):
        d=self.edit.document();o=d.defaultTextOption()
        o.setFlags(o.flags()^(QTextOption.ShowTabsAndSpaces|QTextOption.ShowLineAndParagraphSeparators));d.setDefaultTextOption(o)
    def insert_text(self,title,prompt,prefix=''):
        text,ok=QInputDialog.getText(self,title,prompt)
        if ok and text:self.edit.insertPlainText(prefix+text)
    def heading_list(self):
        b=self.edit.document().begin();out=[]
        while b.isValid():
            if b.blockFormat().headingLevel():out.append((b.blockFormat().headingLevel(),b.text()))
            b=b.next()
        return out
    def contents(self):
        headings=self.heading_list()
        if not headings:QMessageBox.information(self,'Table of Contents','Apply Heading 1 or Heading 2 to a paragraph first.');return
        self.edit.insertPlainText('Contents\n'+'\n'.join('    '*(level-1)+text for level,text in headings)+'\n')
    def caption(self):
        label,ok=QInputDialog.getItem(self,'Insert Caption','Label',['Figure','Table','Equation'],0,False)
        if ok:
            import re
            nums=[int(n) for n in re.findall(r'^'+label+r' (\d+)\b',self.edit.toPlainText(),re.M)]
            self.insert_text('Insert Caption','Caption text',f'{label} {max(nums,default=0)+1}. ')
    def load_recipients(self):
        path,_=QFileDialog.getOpenFileName(self,'Select Recipients','','CSV files (*.csv)')
        if not path:return
        try:
            with open(path,encoding='utf-8-sig',newline='') as f:
                reader=csv.DictReader(f);fields=reader.fieldnames or [];people=list(reader)
            if not fields or not people or len(set(fields))!=len(fields) or any(not k for k in fields):raise ValueError('Use a header row with unique field names and at least one recipient.')
            if any(None in row or None in row.values() for row in people):raise ValueError('Every row must have the same number of columns.')
            self.people=people;self.record=0;self.statusBar().showMessage(f'{len(people)} recipients loaded',5000)
        except (ValueError,OSError,csv.Error) as e:QMessageBox.warning(self,'Select Recipients',str(e))
    def have_people(self):
        if not self.people:self.load_recipients()
        return bool(self.people)
    def merge_field(self):
        if self.have_people():
            k,ok=QInputDialog.getItem(self,'Insert Merge Field','Field',list(self.people[0]),0,False)
            if ok:self.edit.insertPlainText('«'+k+'»')
    def merged(self,row):
        doc=self.edit.document().clone();doc.setDefaultFont(self.base_font)
        copy_properties(self.edit.document(),doc)
        # Match once against the template, so values containing field markers stay literal.
        import re
        edits=[];b=doc.begin()
        while b.isValid():
            text=b.text()
            for m in re.finditer('«([^«»]+)»',text):
                if m[1] in row:
                    offsets=[len(text[:i].encode('utf-16-le'))//2 for i in m.span()]
                    edits.append((b.position()+offsets[0],b.position()+offsets[1],row[m[1]]))
            b=b.next()
        c=QTextCursor(doc)
        for start,end,value in reversed(edits):
            c.setPosition(start);c.setPosition(end,QTextCursor.KeepAnchor);c.insertText(value)
        return doc
    def merge_preview(self):
        if not self.have_people():return
        n,ok=QInputDialog.getInt(self,'Preview Results','Recipient',self.record+1,1,len(self.people))
        if not ok:return
        self.record=n-1;doc=self.merged(self.people[self.record]);dlg=QDialog(self);dlg.setWindowTitle('Preview Results');layout=QVBoxLayout(dlg);text=QTextBrowser();text.setDocument(doc);layout.addWidget(text);dlg.resize(640,480);dlg.exec_()
    def finish_merge(self):
        if not self.have_people():return
        path,_=QFileDialog.getSaveFileName(self,'Finish & Merge','letters.zip','ZIP archive (*.zip)')
        if not path:return
        from tempfile import NamedTemporaryFile
        import os
        target=Path(path)
        try:
            with TemporaryDirectory(dir=target.parent) as temp:
                stage=Path(temp)/'output.zip'
                with ZipFile(stage,'w',ZIP_DEFLATED) as z:
                    for i,row in enumerate(self.people,1):
                        filename=Path(temp)/f'letter-{i:04d}.docx';save(filename,self.merged(row));z.write(filename,filename.name)
                os.replace(stage,target)
            self.statusBar().showMessage(f'Saved {len(self.people)} letters',5000)
        except Exception as e:QMessageBox.warning(self,'Finish & Merge',str(e))
    def preview_print(self):
        dlg=QPrintPreviewDialog(self.printer(),self);dlg.paintRequested.connect(self.edit.document().print_);dlg.exec_()
    def recent(self,path=None):
        cfg=QSettings('ClassicWriter','ClassicWriter');items=cfg.value('recent',[],type=list)
        if path is not None:
            name=str(Path(path).resolve());items=([name]+[p for p in items if p!=name])[:8];cfg.setValue('recent',items)
        return items
    def office_menu(self):
        from PyQt5.QtWidgets import (QMenu,QWidget,QWidgetAction,QGridLayout,QPushButton,
                                    QLabel,QFrame,QFontDialog)
        from PyQt5.QtGui import QFont
        menu=QMenu(self);holder=QWidget();holder.setMinimumWidth(490)
        holder.setStyleSheet("QWidget {color:#243953} QPushButton {text-align:left;padding:5px 12px} QPushButton:hover {background:#ffe5a0} QLabel#recentHead {color:#385477;font-weight:bold}")
        grid=QGridLayout(holder);grid.setContentsMargins(5,5,5,6);grid.setHorizontalSpacing(12);grid.setVerticalSpacing(0)
        def button(label,row,column,callback=None,submenu=None):
            b=QPushButton(label);grid.addWidget(b,row,column)
            if submenu:
                m=QMenu(b)
                for text,fn in submenu:
                    a=m.addAction(text)
                    if fn:a.triggered.connect(lambda checked=False,fn=fn:(menu.close(),fn()))
                    else:a.setEnabled(False)
                b.setMenu(m)
            elif callback:b.clicked.connect(lambda checked=False:(menu.close(),callback()))
            else:b.setEnabled(False)
            return b
        for i,(label,key) in enumerate([('New','New'),('Open','Open…'),('Save','Save')]):button(label,i,0,self.actions[key].trigger)
        button('Save As',3,0,submenu=[('Word Document…',self.actions['Save As…'].trigger),('PDF…',self.pdf)])
        button('Print',4,0,submenu=[('Print…',self.print_doc),('Print Preview',self.preview_print)])
        button('Prepare',5,0,submenu=[('Properties',self.properties),('Inspect Document',None),('Encrypt Document',None)])
        button('Send',6,0);button('Publish',7,0);button('Close',8,0,self.close)
        line=QFrame();line.setFrameShape(QFrame.VLine);grid.addWidget(line,0,1,9,1)
        title=QLabel('Recent Documents');title.setObjectName('recentHead');grid.addWidget(title,0,2)
        for i,path in enumerate(self.recent()[:8],1):button(str(i)+'   '+Path(path).name,i,2,lambda path=path:self.load(Path(path)))
        def options():
            font,ok=QFontDialog.getFont(self.edit.document().defaultFont(),self,'Default font for new documents')
            if ok:
                cfg=QSettings('ClassicWriter','ClassicWriter');cfg.setValue('defaultFont',font.family());cfg.setValue('defaultSize',max(1,font.pointSize()))
        button('Writer Options',9,0,options);button('Exit Classic Writer',9,2,self.close);grid.setColumnStretch(2,1)
        widget_action=QWidgetAction(menu);widget_action.setDefaultWidget(holder);menu.addAction(widget_action)
        menu.exec_(self.orb.mapToGlobal(self.orb.rect().bottomLeft()))
    def annotate(self,kind):
        c=self.edit.textCursor()
        if not c.hasSelection():c.select(QTextCursor.WordUnderCursor)
        if not c.hasSelection():QMessageBox.information(self,kind,'Select some text first.');return
        f=QTextCharFormat()
        if kind=='New Comment':
            text,ok=QInputDialog.getMultiLineText(self,kind,'Comment')
            if not ok or not text:return
            import uuid
            f.setProperty(QTextFormat.UserProperty+1,uuid.uuid4().hex);f.setProperty(QTextFormat.UserProperty+2,text);f.setToolTip(text)
        else:
            url,ok=QInputDialog.getText(self,'Insert Hyperlink','URL')
            if not ok or not url:return
            f.setAnchor(True);f.setAnchorHref(url);f.setFontUnderline(True)
        c.mergeCharFormat(f);self.edit.setTextCursor(c)
    def comments(self):
        out=[];block=self.edit.document().begin()
        while block.isValid():
            it=block.begin()
            while not it.atEnd():
                frag=it.fragment();it+=1;fmt=frag.charFormat();uid=fmt.property(QTextFormat.UserProperty+1)
                if uid:out.append((uid,frag.position(),frag.length(),fmt.property(QTextFormat.UserProperty+2)))
            block=block.next()
        return out
    def comment_action(self,action):
        c=self.edit.textCursor();items=self.comments()
        if not items:self.statusBar().showMessage('No comments in this document.',4000);return
        if action=='Delete':
            current=next((i for i in items if i[1]<=c.selectionStart()<i[1]+i[2]),None)
            if current:
                f=QTextCharFormat();f.setProperty(QTextFormat.UserProperty+1,'');f.setProperty(QTextFormat.UserProperty+2,'');f.setToolTip('')
                c.beginEditBlock()
                for uid,pos,length,text in items:
                    if uid==current[0]:c.setPosition(pos);c.setPosition(pos+length,QTextCursor.KeepAnchor);c.mergeCharFormat(f)
                c.endEditBlock()
            return
        choices=items if action=='Next' else items[::-1]
        uid,pos,length,text=next((i for i in choices if (i[1]>=c.selectionEnd() if action=='Next' else i[1]<c.selectionStart())),choices[0])
        c.setPosition(pos);c.setPosition(pos+length,QTextCursor.KeepAnchor);self.edit.setTextCursor(c);QMessageBox.information(self,'Comment',str(text))
    def list_style(self,ordered):
        from PyQt5.QtGui import QTextListFormat
        c=self.edit.textCursor();c.createList(QTextListFormat.ListDecimal if ordered else QTextListFormat.ListDisc)
    def properties(self):
        from PyQt5.QtWidgets import QFormLayout,QLineEdit
        dlg=QDialog(self);dlg.setWindowTitle('Document Properties');layout=QFormLayout(dlg)
        d=self.edit.document();fields={}
        for name in ('Title','Author','Subject','Keywords'):
            fields[name]=QLineEdit(d.property(name) or '');layout.addRow(name,fields[name])
        btn=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel);btn.accepted.connect(dlg.accept);btn.rejected.connect(dlg.reject);layout.addRow(btn)
        if dlg.exec_()==QDialog.Accepted:
            for name,line in fields.items():d.setProperty(name,line.text())
            d.setModified(True)
    def page_text(self,name):
        d=self.edit.document()
        if name=='Page Number':
            on,ok=QInputDialog.getItem(self,name,'Footer page number',['Show','Hide'],int(not bool(d.property('PageNumber'))),False)
            if ok:d.setProperty('PageNumber',on=='Show')
        else:
            text,ok=QInputDialog.getText(self,name,name+' text',text=d.property(name) or '')
            if ok:d.setProperty(name,text)
        if ok:d.setModified(True);self.statusBar().showMessage('Updated '+name+' in DOCX page setup',3500)
    def page_size(self,key):
        d=self.edit.document()
        from files import PAGES
        values=['Portrait','Landscape'] if key=='Orientation' else list(PAGES)
        choice,ok=QInputDialog.getItem(self,key,key,values,values.index(d.property(key)) if d.property(key) in values else 0,False)
        if ok:d.setProperty(key,choice);d.setModified(True);self.set_zoom(self.zoom)
    def note(self,kind):
        text,ok=QInputDialog.getMultiLineText(self,'Insert '+kind,kind+' text')
        if not ok or not text:return
        fmt=QTextCharFormat();fmt.setVerticalAlignment(QTextCharFormat.AlignSuperScript)
        fmt.setProperty(QTextFormat.UserProperty+3,kind);fmt.setProperty(QTextFormat.UserProperty+4,text);fmt.setToolTip(text)
        count=0;b=self.edit.document().begin()
        while b.isValid():
            it=b.begin()
            while not it.atEnd():
                if it.fragment().charFormat().property(QTextFormat.UserProperty+3)==kind:count+=1
                it+=1
            b=b.next()
        c=self.edit.textCursor();base=c.charFormat();c.insertText(str(count+1),fmt);c.setCharFormat(QTextCharFormat());self.edit.setTextCursor(c)
    def proof_language(self):
        langs=sorted(p.stem for p in Path('/usr/share/hunspell').glob('*.dic') if p.with_suffix('.aff').exists())
        if not langs:QMessageBox.warning(self,'Set Language','No local Hunspell dictionaries found.');return
        name,ok=QInputDialog.getItem(self,'Set Language','Dictionary for spelling',langs,0,False)
        if ok:self.proof_lang=name
    def spelling(self):
        from proofing import Dictionary
        import re
        try:dictionary=Dictionary(getattr(self,'proof_lang','en_US'))
        except OSError as e:QMessageBox.warning(self,'Spelling',str(e));return
        try:
            b=self.edit.document().begin();positions=[]
            while b.isValid():
                text=b.text()
                for m in re.finditer(r"[^\W\d_]+(?:['’][^\W\d_]+)*",text):
                    positions.append((b.position()+len(text[:m.start()].encode('utf-16-le'))//2,m.group()))
                b=b.next()
            delta=0;ignore=set()
            for pos,word in positions:
                if word in ignore or dictionary.spell(word):continue
                suggestions=dictionary.suggest(word)
                choices=['Ignore once','Ignore all']+suggestions
                result,ok=QInputDialog.getItem(self,'Spelling','Possible misspelling: '+word,choices,0,True)
                if not ok:return
                if result=='Ignore all':ignore.add(word);continue
                if result=='Ignore once':continue
                c=QTextCursor(self.edit.document());c.setPosition(pos+delta);length=len(word.encode('utf-16-le'))//2
                c.setPosition(pos+delta+length,QTextCursor.KeepAnchor);c.insertText(result);delta+=len(result.encode('utf-16-le'))//2-length
            self.statusBar().showMessage('Spelling check finished.',4000)
        finally:dictionary.close()
    def compare(self):
        import difflib
        from files import read_docx
        path,_=QFileDialog.getOpenFileName(self,'Compare with another document','','Documents (*.docx *.txt)')
        if not path:return
        try:
            other=self.blank()
            if Path(path).suffix.lower()=='.docx':read_docx(path,other)
            else:other.setPlainText(Path(path).read_text(encoding='utf-8-sig'))
            lines=difflib.unified_diff(self.edit.toPlainText().splitlines(),other.toPlainText().splitlines(),fromfile='Current document',tofile=Path(path).name,lineterm='')
            dlg=QDialog(self);dlg.setWindowTitle('Compare document text');v=QVBoxLayout(dlg);view=QTextBrowser();view.setPlainText('\n'.join(lines) or 'Document text is identical.');v.addWidget(view);dlg.resize(680,480);dlg.exec_()
        except Exception as e:QMessageBox.warning(self,'Compare',str(e))
    def clipboard_clear(self):
        self.edit.typing_family=None
        self.edit.textCursor().setCharFormat(QTextCharFormat());self.edit.setCurrentCharFormat(QTextCharFormat())
    def current_image(self):
        c=self.edit.textCursor()
        if not c.hasSelection():c.movePosition(QTextCursor.PreviousCharacter,QTextCursor.KeepAnchor)
        if c.selectionEnd()-c.selectionStart()==1 and c.charFormat().isImageFormat():return c
    def resize_picture(self):
        c=self.current_image()
        if c is None:return
        fmt=c.charFormat().toImageFormat();width,ok=QInputDialog.getInt(self,'Picture Size','Width (pixels)',round(fmt.width()),1,4000)
        if ok:fmt.setHeight(fmt.height()*width/max(fmt.width(),1));fmt.setWidth(width);c.setCharFormat(fmt)
    def table_command(self,name):
        c=self.edit.textCursor();t=c.currentTable()
        if not t:return
        cell=t.cellAt(c);r=cell.row();k=cell.column()
        if name=='Insert Above':t.insertRows(r,1)
        elif name=='Insert Below':t.insertRows(r+1,1)
        elif name=='Insert Left':t.insertColumns(k,1)
        elif name=='Insert Right':t.insertColumns(k+1,1)
        elif name=='Delete Row':t.removeRows(r,1)
        elif name=='Delete Column':t.removeColumns(k,1)
        elif name=='Select Cell':
            cursor=cell.firstCursorPosition();cursor.setPosition(cell.lastCursorPosition().position(),QTextCursor.KeepAnchor);self.edit.setTextCursor(cursor)
        elif name=='Shading':
            from PyQt5.QtWidgets import QColorDialog
            color=QColorDialog.getColor(parent=self)
            if color.isValid():fmt=cell.format();fmt.setBackground(color);cell.setFormat(fmt)
    def sources(self):
        import json
        return json.loads(self.edit.document().property('sources') or '[]')
    def cite(self):
        import json
        sources=self.sources();names=[f'{a} ({y}). {t}' for a,y,t in sources]
        selected,ok=QInputDialog.getItem(self,'Insert Citation','Source',names+['Add New Source…'],0,False)
        if not ok:return
        if selected=='Add New Source…':
            fields=[]
            for label in ('Author','Year','Title'):
                text,ok=QInputDialog.getText(self,'Create Source',label)
                if not ok or not text.strip():return
                fields.append(text.strip())
            sources.append(fields);self.edit.document().setProperty('sources',json.dumps(sources));self.edit.document().setModified(True)
        else:fields=sources[names.index(selected)]
        style=getattr(self,'citation_style','APA')
        value={'APA':fields[0]+', '+fields[1],'MLA':fields[0],'Chicago':fields[0]+' '+fields[1]}[style]
        self.edit.insertPlainText('('+value+')')
    def bibliography(self):
        sources=self.sources()
        if not sources:QMessageBox.information(self,'Bibliography','Add a source using Insert Citation first.');return
        style=getattr(self,'citation_style','APA')
        if style=='MLA':
            self.edit.insertPlainText('Works Cited\n'+'\n'.join(f'{a}. {t}. {y}.' for a,y,t in sorted(sources))+'\n')
            return
        if style=='Chicago':
            self.edit.insertPlainText('Bibliography\n'+'\n'.join(f'{a}. {y}. {t}.' for a,y,t in sorted(sources))+'\n')
            return
        self.edit.insertPlainText('Bibliography\n'+'\n'.join(f'{a} ({y}). {t}.' for a,y,t in sorted(sources))+'\n')
