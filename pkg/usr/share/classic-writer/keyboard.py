"""Word-style keyboard commands for the document editing surface."""
import re
from PyQt5.QtCore import QObject,QEvent,Qt,QSettings,QPointF,QDate,QTime
from PyQt5.QtGui import QKeySequence,QTextCursor,QTextCharFormat,QTextBlockFormat,QFont,QTextDocumentFragment
from PyQt5.QtWidgets import (QApplication,QInputDialog,QMessageBox,QFontDialog,QMenu,QDialog,
                              QVBoxLayout,QTextBrowser,QDockWidget,QListWidget)
from pathlib import Path

class Keyboard(QObject):
    def __init__(self,window):
        super().__init__(window)
        self.w=window;self.e=window.edit;self.keys={};self.guide=[];self.spike=[]
        self.format_copy=None;self.alt=False;self.keytips=False;self.extent=0
        self.last_edit=[];self.location=-1;self.repeat=None
        for name,action in window.actions.items():
            shortcuts=action.shortcuts()
            if shortcuts:
                self.bind('Ribbon and editing',name,[k.toString() for k in shortcuts],action.trigger)
        def reg(section,name,keys,fn):self.bind(section,name,keys.split('|'),fn)
        section='File, window and interface'
        for title,keys,target in [('Open document','Ctrl+F12|Ctrl+Alt+F2','Open…'),('Save document','Shift+F12|Alt+Shift+F2','Save'),('Print','Ctrl+Shift+F12','Print…'),('Close document','Ctrl+F4|Alt+F4','Close')]:
            reg(section,title,keys,window.actions[target].trigger)
        reg(section,'Print preview','Ctrl+F2',window.preview_print)
        reg(section,'Help and shortcut reference','F1',self.help)
        reg(section,'Show or hide ribbon controls','Ctrl+F1',lambda:window.ribbon.setVisible(window.ribbon.isHidden()))
        reg(section,'Maximize or restore window','Ctrl+F10',lambda:window.showNormal() if window.isMaximized() else window.showMaximized())
        reg(section,'Restore window','Ctrl+F5|Alt+F5',window.showNormal)
        reg(section,'Next document in this process','Ctrl+F6',lambda:self.switch_window(1))
        reg(section,'Previous document in this process','Ctrl+Shift+F6',lambda:self.switch_window(-1))
        reg(section,'Next interface area','F6',lambda:self.focus_area(1))
        reg(section,'Previous interface area','Shift+F6',lambda:self.focus_area(-1))
        reg(section,'Activate tab KeyTips','F10',self.tips)
        reg(section,'Zoom in','Ctrl++',lambda:window.set_zoom(window.zoom+10))
        section='Font and text'
        reg(section,'Font dialog','Ctrl+D',self.font_dialog)
        reg(section,'Choose font family','Ctrl+Shift+F',lambda:self.combo(window.fonts))
        reg(section,'Choose font size','Ctrl+Shift+P',lambda:self.combo(window.sizes))
        reg(section,'Increase by one point','Ctrl+]',lambda:self.point(1))
        reg(section,'Decrease by one point','Ctrl+[',lambda:self.point(-1))
        reg(section,'All capitals','Ctrl+Shift+A',lambda:self.caps(QFont.AllUppercase))
        reg(section,'Small capitals','Ctrl+Shift+K',lambda:self.caps(QFont.SmallCaps))
        reg(section,'Apply Symbol family (rendering requires that font)','Ctrl+Shift+Q',lambda:window.pick_family('Symbol'))
        reg(section,'Subscript','Ctrl+=',lambda:window.baseline(False))
        reg(section,'Superscript','Ctrl+Shift+=|Ctrl+Shift++',lambda:window.baseline(True))
        reg(section,'Copy character formatting','Ctrl+Shift+C',self.copy_format)
        reg(section,'Paste character formatting','Ctrl+Shift+V',self.paste_format)
        reg(section,'Paste Special (plain text or available HTML)','Ctrl+Alt+V',self.paste_special)
        reg(section,'Inspect formatting','Shift+F1',self.inspect)
        section='Paragraphs and styles'
        reg(section,'Increase indent','Ctrl+M',lambda:window.block_change('indent',48))
        reg(section,'Decrease indent','Ctrl+Shift+M',lambda:window.block_change('indent',-48))
        reg(section,'Increase hanging indent','Ctrl+T',lambda:self.hanging(48))
        reg(section,'Decrease hanging indent','Ctrl+Shift+T',lambda:self.hanging(-48))
        reg(section,'Reset paragraph formatting','Ctrl+Q',self.reset_paragraph)
        reg(section,'Toggle extra space before paragraph','Ctrl+0',self.space_before)
        reg(section,'Apply bullets','Ctrl+Shift+L',lambda:window.list_style(False))
        reg(section,'Heading 3','Ctrl+Alt+3',lambda:self.style(3))
        reg(section,'Normal style','Ctrl+Shift+N',lambda:self.style(0))
        reg(section,'Apply Styles dialog','Ctrl+Shift+S',self.styles)
        reg(section,'Styles pane','Ctrl+Alt+Shift+S',self.styles_pane)
        reg(section,'Close Styles pane','Alt+Shift+C',lambda:self.dock.hide() if hasattr(self,'dock') else None)
        reg(section,'Promote paragraph level','Alt+Shift+Left',lambda:self.style(max(1,(self.cursor().blockFormat().headingLevel() or 4)-1)))
        reg(section,'Demote paragraph level','Alt+Shift+Right',lambda:self.style(min(3,(self.cursor().blockFormat().headingLevel() or 0)+1)))
        section='Navigation and selection'
        reg(section,'Go To page or paragraph','Ctrl+G|F5',self.goto)
        for key,operation in [('Up',QTextCursor.PreviousBlock),('Down',QTextCursor.NextBlock)]:
            for select in (False,True):
                name=('Select to' if select else 'Go to')+' '+('previous' if key=='Up' else 'next')+' paragraph boundary'
                reg(section,name,'Ctrl+'+('Shift+' if select else '')+key,lambda op=operation,sel=select:self.e.moveCursor(op,QTextCursor.KeepAnchor if sel else QTextCursor.MoveAnchor))
        reg(section,'Repeat Find','Shift+F4',self.find_again)
        reg(section,'Previous edit location','Shift+F5|Ctrl+Alt+Z',self.previous_edit)
        for key,delta in [('PgUp',-1),('PgDown',1)]:
            reg(section,'Move by one screen '+key,key,lambda d=delta:self.page_move(d,False))
            reg(section,'Select by one screen '+key,'Shift+'+key,lambda d=delta:self.page_move(d,True))
            reg(section,'Move by one paper page '+key,'Ctrl+'+key,lambda d=delta:self.paper_move(d))
            reg(section,'Go to visible '+('top' if delta<0 else 'bottom'),'Ctrl+Alt+'+key,lambda d=delta:self.visible_edge(d))
        reg(section,'Extend selection (word, sentence, paragraph, document)','F8',lambda:self.extend(1))
        reg(section,'Reduce extended selection','Shift+F8',lambda:self.extend(-1))
        reg(section,'Keyboard context menu','Shift+F10',self.context)
        section='Edit and insert'
        for name,key in [('Copy','Ctrl+Ins'),('Cut','Shift+Del'),('Paste','Shift+Ins')]:
            reg(section,name,key,window.actions[name].trigger)
        reg(section,'Cut selection to Spike','Ctrl+F3',self.spike_cut)
        reg(section,'Paste and clear Spike','Ctrl+Shift+F3',self.spike_paste)
        reg(section,'Save selection as AutoText','Alt+F3',self.save_autotext)
        reg(section,'Expand named AutoText','F3',self.autotext)
        reg(section,'Toggle overwrite','Ins',lambda:self.e.setOverwriteMode(not self.e.overwriteMode()))
        reg(section,'Convert Unicode hex code or character','Alt+X',self.hexcode)
        for key,label,char in [('Ctrl+Shift+Space','Nonbreaking space','\u00a0'),('Ctrl+Shift+-','Nonbreaking hyphen','\u2011'),('Ctrl+-','Optional hyphen','\u00ad'),('Ctrl+Alt+C','Copyright','©'),('Ctrl+Alt+R','Registered trademark','®'),('Ctrl+Alt+T','Trademark','™'),('Ctrl+Alt+E','Euro','€'),('Ctrl+Alt+.','Ellipsis','…'),('Ctrl+Num+-','En dash','–'),('Ctrl+Alt+Num+-','Em dash','—')]:
            reg(section,label,key,lambda ch=char:self.e.insertPlainText(ch))
        reg(section,'Word count','Ctrl+Shift+G',window.actions['Word Count'].trigger)
        section='Tables'
        for key,where in [('Alt+Home','row start'),('Alt+End','row end'),('Alt+PgUp','column start'),('Alt+PgDown','column end'),('Ctrl+Tab','literal tab')]:
            reg(section,where,key,lambda where=where:self.cell(where))
        reg('Edit and insert','Move selected rich text to cursor, then Enter','F2',lambda:self.transfer(True))
        reg('Edit and insert','Copy selected rich text to cursor, then Enter','Shift+F2',lambda:self.transfer(False))
        reg('Edit and insert','Repeat last keyboard formatting action','F4',lambda:self.repeat() if self.repeat else None)
        reg('Paragraphs and styles','Move current text paragraph up','Alt+Shift+Up',lambda:self.move_paragraph(-1))
        reg('Paragraphs and styles','Move current text paragraph down','Alt+Shift+Down',lambda:self.move_paragraph(1))
        self.repeat_keys={int(QKeySequence(k)[0]) for k in ['Ctrl+B','Ctrl+I','Ctrl+U','Ctrl+]','Ctrl+[','Ctrl+Shift+.','Ctrl+Shift+,','Ctrl+M','Ctrl+Shift+M','Ctrl+1','Ctrl+2','Ctrl+5']}
        self.reset_document()
        QApplication.instance().installEventFilter(self)
    def cursor(self):return self.e.textCursor()
    def bind(self,section,name,keys,fn):
        for key in keys:
            seq=QKeySequence(key)
            if not seq.isEmpty():self.keys[int(seq[0])]=fn
        self.guide.append((section,name,keys))
    def reset_document(self):
        self.pending=None;self.repeat=None;self.extent=0;self.last_edit=[];self.location=-1
        self.e.document().contentsChange.connect(self.remember)
    def remember(self,pos,removed,added):
        if not (removed or added):return
        if not self.last_edit or abs(pos-self.last_edit[-1])>3:self.last_edit.append(pos)
        else:self.last_edit[-1]=pos
        self.last_edit=self.last_edit[-20:];self.location=-1
    def previous_edit(self):
        if self.last_edit:
            self.location=(self.location-1)%len(self.last_edit) if self.location>=0 else len(self.last_edit)-1
            c=self.cursor();c.setPosition(min(self.last_edit[self.location],self.e.document().characterCount()-1));self.e.setTextCursor(c)
    def combo(self,combo):combo.setFocus();combo.lineEdit().selectAll()
    def point(self,delta):
        self.w.font_size(str((self.e.currentCharFormat().fontPointSize() or self.e.document().defaultFont().pointSizeF())+delta))
    def font_dialog(self):
        font,ok=QFontDialog.getFont(self.e.currentFont(),self.w,'Font')
        if ok:
            self.w.pick_family(font.family());f=QTextCharFormat();f.setFont(font);self.e.mergeCurrentCharFormat(f);self.w.cursor_changed()
    def copy_format(self):self.format_copy=QTextCharFormat(self.e.currentCharFormat())
    def paste_format(self):
        if self.format_copy is not None:self.e.mergeCurrentCharFormat(self.format_copy);self.e.typing_family=self.format_copy.fontFamily();self.w.cursor_changed()
    def caps(self,kind):
        f=QTextCharFormat();f.setFontCapitalization(QFont.MixedCase if self.e.currentFont().capitalization()==kind else kind);self.e.mergeCurrentCharFormat(f)
    def inspect(self):
        f=self.e.currentFont();c=self.cursor()
        QMessageBox.information(self.w,'Formatting',f'{f.family()}, {f.pointSizeF():g} pt\nBold: {f.bold()}   Italic: {f.italic()}   Underline: {f.underline()}\nParagraph {c.blockNumber()+1}, heading level {c.blockFormat().headingLevel()}')
    def paste_special(self):
        data=QApplication.clipboard().mimeData()
        if data is None:return
        choices=['Plain text']+(['Formatted HTML'] if data.hasHtml() else [])
        choice,ok=QInputDialog.getItem(self.w,'Paste Special','Paste as',choices,0,False)
        if ok:
            if choice=='Formatted HTML':self.e.insertHtml(data.html())
            else:self.e.insertPlainText(data.text())
    def hanging(self,delta):
        c=self.cursor();old=c.blockFormat();hang=max(0,-old.textIndent()+delta)
        f=QTextBlockFormat();f.setLeftMargin(max(0,old.leftMargin()+old.textIndent()+hang));f.setTextIndent(-hang);c.mergeBlockFormat(f)
    def reset_paragraph(self):
        c=self.cursor();f=QTextBlockFormat();f.setHeadingLevel(c.blockFormat().headingLevel());c.setBlockFormat(f)
    def space_before(self):
        c=self.cursor();f=QTextBlockFormat();f.setTopMargin(0 if c.blockFormat().topMargin() else 16);c.mergeBlockFormat(f)
    def style(self,level):
        self.w.apply_style([14,18,16,15][level],level!=0)
        c=self.cursor();f=c.blockFormat();f.setHeadingLevel(level);c.setBlockFormat(f)
    def styles(self):
        names=['Normal','Heading 1','Heading 2','Heading 3'];v,ok=QInputDialog.getItem(self.w,'Apply Styles','Style',names,0,False)
        if ok:self.style(names.index(v))
    def styles_pane(self):
        if not hasattr(self,'dock'):
            self.dock=QDockWidget('Styles',self.w);choices=QListWidget();choices.addItems(['Normal','Heading 1','Heading 2','Heading 3'])
            choices.itemActivated.connect(lambda item:self.style(choices.row(item)));self.dock.setWidget(choices);self.w.addDockWidget(Qt.RightDockWidgetArea,self.dock)
        self.dock.show();self.dock.widget().setFocus()
    def goto(self):
        kind,ok=QInputDialog.getItem(self.w,'Go To','Destination',['Page','Paragraph'],0,False)
        if not ok:return
        d=self.e.document();page=kind=='Page';n,ok=QInputDialog.getInt(self.w,'Go To',kind,1,1,max(1,d.pageCount() if page else d.blockCount()))
        if ok:
            c=self.at_y((n-1)*self.e.page.height()+d.documentMargin()+1) if page else QTextCursor(d.findBlockByNumber(n-1))
            self.e.setTextCursor(c);self.w.scroll.follow(self.e.cursorRect())
    def at_y(self,y):
        d=self.e.document();p=QPointF(d.documentMargin()+1,max(0,y));pos=d.documentLayout().hitTest(p,Qt.FuzzyHit)
        c=self.cursor();c.setPosition(max(0,min(pos,d.characterCount()-1)));return c
    def page_move(self,delta,select):
        c=self.cursor();old=self.e.cursorRect();dist=self.w.scroll.viewport().height()/self.w.scroll.transform().m22()
        target=self.at_y(old.center().y()+delta*dist);c.setPosition(target.position(),QTextCursor.KeepAnchor if select else QTextCursor.MoveAnchor);self.e.setTextCursor(c)
    def paper_move(self,delta):
        h=self.e.page.height();page=int(self.e.cursorRect().center().y()/h)
        self.e.setTextCursor(self.at_y(max(0,min(self.e.document().pageCount()-1,page+delta))*h+self.e.document().documentMargin()+1))
    def visible_edge(self,delta):
        view=self.w.scroll;r=view.viewport().rect();pt=r.topLeft() if delta<0 else r.bottomLeft()
        self.e.setTextCursor(self.at_y(view.sheet.mapFromScene(view.mapToScene(pt)).y()))
    def find_again(self):
        text=getattr(self.w,'last_search','')
        if not text:self.w.find();return
        if not self.e.find(text):
            c=self.e.document().find(text)
            if not c.isNull():self.e.setTextCursor(c)
    def extend(self,change):
        self.extent=max(0,min(5,self.extent+change));c=self.cursor()
        units=[None,None,QTextCursor.WordUnderCursor,None,QTextCursor.BlockUnderCursor,QTextCursor.Document]
        if units[self.extent] is not None:c.select(units[self.extent])
        elif self.extent==3:
            b=c.block();pos=c.selectionStart()-b.position();text=b.text()
            start=max([m.end() for m in re.finditer(r'[.!?।]+\s*',text[:max(0,pos)])] or [0]);end=re.search(r'[.!?।]+',text[max(pos,0):])
            c.setPosition(b.position()+start);c.setPosition(b.position()+(max(pos,0)+end.end() if end else len(text)),QTextCursor.KeepAnchor)
        elif change<0:c.clearSelection()
        self.e.setTextCursor(c)
    def context(self):
        menu=self.e.createStandardContextMenu();menu.exec_(self.e.viewport().mapToGlobal(self.e.cursorRect().bottomLeft()))
    def spike_cut(self):
        c=self.cursor()
        if c.hasSelection():self.spike.append(c.selection());c.removeSelectedText()
    def spike_paste(self):
        if not self.spike:return
        c=self.cursor();c.beginEditBlock()
        for n,frag in enumerate(self.spike):
            if n:c.insertBlock()
            c.insertFragment(frag)
        c.endEditBlock();self.spike.clear()
    def transfer(self,move):
        c=self.cursor()
        if c.hasSelection():
            self.pending=(QTextCursor(c),move);self.w.statusBar().showMessage('Choose the destination, then press Enter. Esc cancels.')
    def finish_transfer(self):
        src,move=self.pending;dst=self.cursor();self.pending=None;self.w.statusBar().clearMessage()
        if src.selectionStart()<=dst.position()<=src.selectionEnd():return
        frag=src.selection();dst.beginEditBlock()
        if move:src.removeSelectedText()
        dst.insertFragment(frag);dst.endEditBlock();self.e.setTextCursor(dst)
    def move_paragraph(self,delta):
        c=self.cursor()
        if c.currentTable():return
        block=c.block();neighbor=block.previous() if delta<0 else block.next()
        if not neighbor.isValid() or QTextCursor(neighbor).currentTable():return
        first,second=(neighbor,block) if delta<0 else (block,neighbor)
        def content(b):
            r=QTextCursor(b);r.movePosition(QTextCursor.EndOfBlock,QTextCursor.KeepAnchor);return r.selection(),b.blockFormat()
        a,fmt_a=content(first);b,fmt_b=content(second)
        start=first.position();c.beginEditBlock();c.setPosition(start);c.setPosition(second.position()+second.length()-1,QTextCursor.KeepAnchor)
        c.removeSelectedText();c.setBlockFormat(fmt_b);c.insertFragment(b);c.insertBlock(fmt_a);c.insertFragment(a);c.endEditBlock()
        if delta<0:c.setPosition(start)
        self.e.setTextCursor(c)
    def save_autotext(self):
        c=self.cursor()
        if not c.hasSelection():return
        name,ok=QInputDialog.getText(self.w,'AutoText','Name (one word)')
        if ok and re.fullmatch(r'\w+',name):QSettings('ClassicWriter','AutoText').setValue(name,c.selection().toHtml())
    def autotext(self):
        c=self.cursor();c.select(QTextCursor.WordUnderCursor);html=QSettings('ClassicWriter','AutoText').value(c.selectedText())
        if html:c.insertHtml(html)
    def hexcode(self):
        c=self.cursor()
        if not c.hasSelection():
            b=c.block().text();prefix=b.encode('utf-16-le')[:2*c.positionInBlock()].decode('utf-16-le')
            m=re.search(r'[0-9A-Fa-f]{2,6}$',prefix)
            if m:c.setPosition(c.position()-len(m[0]),QTextCursor.KeepAnchor)
            else:c.movePosition(QTextCursor.PreviousCharacter,QTextCursor.KeepAnchor)
        text=c.selectedText()
        if re.fullmatch(r'[0-9a-fA-F]{2,6}',text):
            n=int(text,16)
            if n>0x10ffff or 0xd800<=n<=0xdfff:return
            c.insertText(chr(n))
        elif len(text)==1:c.insertText(f'{ord(text):04X}')
    def cell(self,where):
        c=self.cursor();t=c.currentTable()
        if not t:return
        if where=='literal tab':c.insertText('\t');return
        cell=t.cellAt(c);r,k=cell.row(),cell.column()
        if where=='row start':k=0
        elif where=='row end':k=t.columns()-1
        elif where=='column start':r=0
        else:r=t.rows()-1
        self.e.setTextCursor(t.cellAt(r,k).firstCursorPosition())
    def switch_window(self,delta):
        wins=sorted((w for w in QApplication.topLevelWidgets() if isinstance(w,type(self.w)) and w.isVisible()),key=id)
        if self.w in wins:
            target=wins[(wins.index(self.w)+delta)%len(wins)]
            target.raise_();target.activateWindow();target.edit.setFocus()
    def focus_area(self,delta):
        widgets=[self.e,self.w.tabs,self.w.fonts,self.w.input_mode];focus=QApplication.focusWidget();i=next((i for i,w in enumerate(widgets) if w.hasFocus() or (focus and w.isAncestorOf(focus))),0)
        widgets[(i+delta)%len(widgets)].setFocus()
    def tips(self):
        self.keytips=True;self.w.statusBar().showMessage('F File   H Home   N Insert   P Page Layout   S References   M Mailings   R Review   W View   ·   Esc cancels')
    def help(self):
        dlg=QDialog(self.w);dlg.setWindowTitle('Classic Writer shortcuts');v=QVBoxLayout(dlg);view=QTextBrowser()
        path=Path(__file__).with_name('SHORTCUTS.md');view.setMarkdown(path.read_text());v.addWidget(view);dlg.resize(760,560);dlg.exec_()
    def eventFilter(self,obj,ev):
        typ=ev.type()
        if typ not in (QEvent.ShortcutOverride,QEvent.KeyPress,QEvent.KeyRelease,QEvent.Wheel):return False
        if self.w is not QApplication.activeWindow() or QApplication.activeModalWidget() or QApplication.activePopupWidget():return False
        if obj not in (self.e,self.e.viewport(),self.w.scroll,self.w.scroll.viewport()):
            if typ not in (QEvent.ShortcutOverride,QEvent.KeyPress) or ev.key()!=Qt.Key_F6 or ev.modifiers() & ~Qt.ShiftModifier or not hasattr(obj,"window") or obj.window()!=self.w:return False
            if typ==QEvent.KeyPress:self.focus_area(-1 if ev.modifiers() & Qt.ShiftModifier else 1)
            ev.accept();return True
        mods=int(ev.modifiers())
        if typ==QEvent.Wheel:
            if mods & Qt.ControlModifier and ev.angleDelta().y():
                self.w.set_zoom(self.w.zoom+(10 if ev.angleDelta().y()>0 else -10));ev.accept();return True
            return False
        key=ev.key()
        if key==Qt.Key_Alt:
            if typ==QEvent.KeyPress:self.alt=True
            elif typ==QEvent.KeyRelease and self.alt:self.tips();self.alt=False
            return False
        if typ==QEvent.KeyRelease:return False
        if typ==QEvent.KeyPress:self.alt=False
        if self.keytips and typ==QEvent.KeyPress:
            self.keytips=False;self.w.statusBar().clearMessage();letters='HNPSMRW'
            if ev.text().upper() and ev.text().upper() in list(letters):
                self.w.tabs.setCurrentIndex(letters.index(ev.text().upper()));return True
            if key==Qt.Key_F:self.w.office_menu();return True
            if key==Qt.Key_Escape:return True
        if self.pending and key in (Qt.Key_Return,Qt.Key_Enter,Qt.Key_Escape) and not mods:
            if typ==QEvent.KeyPress:
                if key==Qt.Key_Escape:self.pending=None;self.w.statusBar().clearMessage()
                else:self.finish_transfer()
            ev.accept();return True
        seq=mods|key
        if mods & Qt.ControlModifier and mods & Qt.ShiftModifier:
            if key in (Qt.Key_Greater,Qt.Key_Period) or ev.text()=='>':seq=int(QKeySequence('Ctrl+Shift+.')[0])
            if key in (Qt.Key_Less,Qt.Key_Comma) or ev.text()=='<':seq=int(QKeySequence('Ctrl+Shift+,')[0])
            if key==Qt.Key_Asterisk:seq=int(QKeySequence('Ctrl+Shift+8')[0])
            if key==Qt.Key_Underscore:seq=int(QKeySequence('Ctrl+Shift+-')[0])
        if key in (Qt.Key_Tab,Qt.Key_Backtab) and mods in (0,Qt.ShiftModifier) and not self.e.raw:
            c=self.cursor();table=c.currentTable()
            if table:
                if typ==QEvent.KeyPress:
                    backward=key==Qt.Key_Backtab or bool(mods)
                    if backward:c.movePosition(QTextCursor.PreviousCell)
                    elif not c.movePosition(QTextCursor.NextCell) and not self.e.isReadOnly():
                        table.appendRows(1);c=table.cellAt(table.rows()-1,0).firstCursorPosition()
                    self.e.setTextCursor(c)
                ev.accept();return True
        fn=self.keys.get(seq)
        if fn:
            ev.accept()
            if typ==QEvent.KeyPress:
                self.e.reset_composition()
                if not self.e.isReadOnly() or seq in self.readonly_keys():
                    fn()
                    if seq in self.repeat_keys:self.repeat=fn
            return True
        if typ==QEvent.KeyPress and self.extent:
            if key==Qt.Key_Escape:self.extent=0;return True
            moves={Qt.Key_Left:QTextCursor.Left,Qt.Key_Right:QTextCursor.Right,Qt.Key_Up:QTextCursor.Up,Qt.Key_Down:QTextCursor.Down}
            if key in moves:
                c=self.cursor();c.movePosition(moves[key],QTextCursor.KeepAnchor);self.e.setTextCursor(c);return True
        return False
    def readonly_keys(self):
        return {int(QKeySequence(k)[0]) for k in ['Ctrl+C','Ctrl+A','Ctrl+F','F1','Ctrl+W','Ctrl+P','Ctrl+F2']}
