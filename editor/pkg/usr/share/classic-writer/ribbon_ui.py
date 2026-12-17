"""The seven ribbon layouts. Coordinates are logical pixels at 100% UI scale."""
from pathlib import Path
from functools import lru_cache
from PyQt5.QtCore import Qt, QRect, QSize, QEvent, QTimer, QSignalBlocker
from PyQt5.QtGui import (QColor, QPixmap, QPainter, QLinearGradient, QFont, QIcon,
                         QTextBlockFormat, QTextCursor, QTextCharFormat, QTextFormat)
from PyQt5.QtWidgets import (QWidget, QToolButton, QTabBar, QLabel, QScrollArea,
    QFrame, QAction, QMenu, QDoubleSpinBox, QSpinBox, QApplication, QToolTip)
from ribbon_commands import ExtraCommands

NAMES=['Home','Insert','Page Layout','References','Mailings','Review','View']
SOURCES=sorted(Path(__file__).with_name('ribbon').glob('*.webp'))

@lru_cache(None)
def artwork(index):
    return QPixmap(str(SOURCES[index]))

def gradient(p,rect,stops):
    g=QLinearGradient(0,rect.top(),0,rect.bottom())
    for position,color in stops:
        g.setColorAt(position,QColor(color))
    p.fillRect(rect,g)

class Tabs(QTabBar):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(31)
        self.setExpanding(False)
        self.setDrawBase(False)
        self.setUsesScrollButtons(True)
        self.setStyleSheet('QTabBar{background:#bfdcfc;color:#214b78;font:14px "Liberation Sans"}'
            'QTabBar::tab{padding:6px 7px;border:1px solid transparent;}'
            'QTabBar::tab:selected{border:1px solid #82acd8;border-bottom:0;border-top-left-radius:4px;border-top-right-radius:4px;background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #fbfdff,stop:1 #dbe9f7)}'
            'QTabBar::tab:hover:!selected{background:#dceefe;border:1px solid #93b8da}')
    def tabSizeHint(self,index):
        if 0<=index<7:return QSize([59,64,101,95,78,70,60][index],31)
        return super().tabSizeHint(index)

class OfficeButton(QToolButton):
    def __init__(self,parent):
        super().__init__(parent)
        self.setGeometry(3,6,49,49)
        self.setAccessibleName('Office menu')
        self.setToolTip('Office menu')
        self.setFocusPolicy(Qt.NoFocus)
    def paintEvent(self,event):
        p=QPainter(self)
        p.drawPixmap(self.rect(),artwork(0),QRect(3,6,49,49))
        if self.underMouse():
            p.setBrush(QColor(255,194,45,54))
            p.setPen(QColor('#d7a246'))
            p.drawEllipse(1,1,46,46)

class QuickBar(QWidget):
    def __init__(self,w):
        super().__init__()
        self.w=w
        self.setFixedHeight(33)
        self.title=QLabel(self)
        self.title.setAlignment(Qt.AlignCenter)
        self.title.setStyleSheet('font:16px "Liberation Sans";color:#345d8b;background:transparent')
        self.buttons=[]
    def setup(self):
        for name,x,width in [('Save',60,24),('Undo',86,32),('Redo',121,27),('Quick Access',156,24)]:
            b=Tile(self,0,name,x,4,width,25)
            if name in self.w.actions:
                b.setDefaultAction(self.w.actions[name])
            else:
                menu=QMenu(b)
                for item in ('New','Open…','Save As…','Print…','Export PDF…'):
                    menu.addAction(self.w.actions[item])
                b.setMenu(menu)
                b.setPopupMode(QToolButton.InstantPopup)
            self.buttons.append(b)
    def resizeEvent(self,event):
        self.title.setGeometry(184,0,max(0,self.width()-368),33)
    def paintEvent(self,event):
        p=QPainter(self)
        gradient(p,self.rect(),[(0,'#e6eff9'),(.26,'#d0e2f8'),(1,'#edf5ff')])
        p.drawPixmap(50,0,artwork(0),50,0,110,32)

class Tile(QToolButton):
    """Each command has its own action, accessible label, focus, state and pointer events."""
    def __init__(self,parent,index,name,x,y,width,height):
        super().__init__(parent)
        self.name=name
        self.setObjectName('command_'+name)
        self.setAccessibleName(name)
        self.setToolTip(name)
        self.setFocusPolicy(Qt.NoFocus)
        self.setGeometry(x,y-(64 if isinstance(parent,Panel) else 0),width,height)
        self.face=artwork(index).copy(x,y,width,height)
        self.selected=False
        self.faded=index==4 and x>=270 or name in ('Delete','Previous','Next','Rotate','Show Notes','Update Figures','Update Index','Update Authorities')
        self.setAttribute(Qt.WA_Hover)
    def mousePressEvent(self,event):
        if event.button()==Qt.LeftButton and hasattr(self,'dropdown') and (
                event.y()>=43 if self.name=='Paste' else event.x()>=self.width()-13):
            event.accept()
            self.dropdown()
            return
        super().mousePressEvent(event)
    def paintEvent(self,event):
        p=QPainter(self)
        if not self.isEnabled() and not self.faded:
            p.setOpacity(.49)
        p.drawPixmap(0,0,self.face)
        p.setOpacity(1)
        if self.isEnabled() and self.faded:
            p.setCompositionMode(QPainter.CompositionMode_Multiply)
            p.drawPixmap(0,0,self.face)
            p.setCompositionMode(QPainter.CompositionMode_SourceOver)
        if self.name in ('Left','Normal','Print Layout') and not self.selected:
            p.fillRect(self.rect(),QColor('#dceaf7'))
            if self.name=='Left':
                p.setPen(QColor('#21334a'))
                for i in range(4):p.drawLine(6,7+i*3,19-4*(i%2),7+i*3)
            elif self.name=='Normal':
                p.drawPixmap(4,4,self.face,4,4,self.width()-8,self.height()-8)
            else:
                p.drawPixmap(3,4,self.face,3,4,self.width()-6,self.height()-8)
        if self.isEnabled() and (self.underMouse() or self.isDown() or self.isChecked() or self.selected):
            if self.selected and self.name in ('Left','Normal','Print Layout') and not self.underMouse():return
            p.setPen(QColor('#d39c40'))
            p.setBrush(QColor(255,182,36,95 if self.isDown() or self.isChecked() or self.selected else 55))
            p.drawRoundedRect(self.rect().adjusted(0,0,-1,-1),2,2)

class HomePanelBase(QWidget):
    offset=0
    def resizeEvent(self,event):
        super().resizeEvent(event)
        self.layout_gallery()
    def layout_gallery(self):
        if self.index!=0 or not hasattr(self,'original'):return
        visible=max(2,min(10,(self.width()-905)//88))
        shift=(10-visible)*88
        self.offset=max(0,min(10-visible,self.offset))
        for widget,rect in self.original:
            if rect.x()>=1613:widget.move(rect.x()-shift,rect.y())
            elif 733<=rect.x()<1613:
                slot=round((rect.x()-733)/88)-self.offset
                widget.move(rect.x()-88*self.offset,rect.y())
                widget.setVisible(0<=slot<visible)
            if widget.name=='Style Up':widget.setEnabled(self.offset>0)
            if widget.name=='Style Down':widget.setEnabled(self.offset+visible<10)
        self.groups[3]=(727,1694-shift,'Styles')
        self.groups[4]=(1694-shift,1782-shift,'Editing')

class Panel(HomePanelBase):
    def __init__(self,index):
        super().__init__()
        self.index=index
        self.groups=[]
        self.setFixedHeight(108)
        self.setAutoFillBackground(False)
    def paintEvent(self,event):
        p=QPainter(self)
        gradient(p,self.rect(),[(0,'#d8e5f5'),(.18,'#c9d9eb'),(.68,'#d5e5f3'),(1,'#e6f5fa')])
        p.setFont(QFont('Liberation Sans',10))
        for x,end,name in self.groups:
            box=QRect(x,2,end-x-2,103)
            p.setPen(QColor('#a3bbd3'))
            p.drawRoundedRect(box,2,2)
            p.setPen(QColor('#edf8ff'))
            p.drawLine(x+1,3,end-3,3)
            band=QRect(x+1,87,end-x-3,17)
            p.fillRect(band,QColor('#c0d9ee'))
            p.setPen(QColor('#446b95'))
            p.drawText(band,Qt.AlignCenter,name)
        p.setPen(QColor('#82a8cc'))
        p.drawLine(0,107,self.width(),107)

class Ribbon(ExtraCommands):
    def __init__(self,w,act):
        self.w=w
        self.e=w.edit
        self.buttons={}
        self.spins={}
        self.panels=[]
        self.register_commands(act)
        for i,title in enumerate(NAMES):
            p=Panel(i)
            self.panels.append(p)
            sc=QScrollArea()
            sc.setWidgetResizable(True)
            sc.setFrameShape(QFrame.NoFrame)
            sc.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            sc.setStyleSheet('QScrollArea{background:transparent} QScrollBar:horizontal{height:7px;background:#dcecf9} QScrollBar::handle:horizontal{background:#86abce;min-width:28px;border-radius:3px} QScrollBar::add-line:horizontal,QScrollBar::sub-line:horizontal{width:0px}')
            sc.setWidget(p)
            w.ribbon.addWidget(sc)
            w.tabs.addTab(title)
            self.p=p
            getattr(self,'tab'+str(i))()
            if i==0:
                p.original=[(widget,widget.geometry()) for widget in p.findChildren(Tile)]
                p.setMinimumWidth(1078)
            else:p.setMinimumWidth(p.groups[-1][1]+1)
        w.tabs.tabBarDoubleClicked.connect(lambda i:w.ribbon.setVisible(w.ribbon.isHidden()))
        self.style='Normal'
        for btn in self.buttons['Select Recipients']:
            btn.clicked.connect(self.sync)
    def groups(self,edges,labels):
        self.p.groups=list(zip(edges,edges[1:],labels.split('|')))
    def tile(self,name,x,y,end,bottom):
        b=Tile(self.p,self.p.index,name,x,y,end-x,bottom-y)
        a=self.w.actions.get(name)
        if a is not None:
            b.setDefaultAction(a)
        else:
            b.setEnabled(False)
            b.setToolTip(name+' • Unavailable in this edition')
        if name in ('Paste','Underline','Bullets','Numbering'):
            b.dropdown=lambda:self.dropdown(name)
        self.buttons.setdefault(name,[]).append(b)
        return b
    def row(self,edges,names,y=69,bottom=149):
        names=names.split('|')
        assert len(edges)==len(names)+1,names
        for x,end,name in zip(edges,edges[1:],names):
            self.tile(name,x,y,end,bottom)
    def stack(self,x,end,names,ys=(69,95,121,148)):
        for y,bottom,name in zip(ys,ys[1:],names.split('|')):
            self.tile(name,x,y,end,bottom)
    def tab0(self):
        self.groups([2,179,485,727,1694,1782],'Clipboard|Font|Paragraph|Styles|Editing')
        self.tile('Paste',6,69,57,149)
        self.stack(58,175,'Cut|Copy|Format Painter')
        for combo,x,width in [(self.w.fonts,184,159),(self.w.sizes,343,48)]:
            combo.setParent(self.p)
            combo.setFixedSize(width,26)
            combo.move(x,14)
            combo.setStyleSheet('QComboBox,QAbstractItemView{font:14px "Liberation Sans";color:#142b45;background:#f2f8ff;border:1px solid #96b1cf;padding:1px}')
            combo.show()
        self.row([394,421,447,478],'Grow Font|Shrink Font|Clear Formatting',78,105)
        self.row([184,211,238,279,308,335,363,399,440,478],'Bold|Italic|Underline|Strikeout|Subscript|Superscript|Change Case|Highlight|Font color',115,141)
        self.row([489,529,568,604,632,660,693,722],'Bullets|Numbering|Multilevel List|Decrease Indent|Increase Indent|Sort|Show/Hide ¶',78,105)
        self.row([489,516,543,570,598,640,680,719],'Left|Center|Right|Justify|Line Spacing|Paragraph Shading|Borders',114,141)
        self.row([733,823,910,998,1086,1174,1262,1350,1438,1526,1612],'Normal|No Spacing|Heading 1|Heading 2|Title|Subtitle|Subtle Emphasis|Emphasis|Intense Emphasis|Strong',74,143)
        self.stack(1613,1633,'Style Up|Style Down|More Styles',(73,96,119,145))
        self.tile('Change Styles',1635,69,1691,149)
        self.stack(1697,1779,'Find|Replace|Select')
        for x,name in [(159,'Clipboard'),(464,'Font'),(706,'Paragraph'),(1673,'Styles')]:
            self.tile(name,x,152,x+16,167)
    def tab1(self):
        self.groups([2,164,224,493,724,895,1232,1347],'Pages|Tables|Illustrations|Links|Header & Footer|Text|Symbols')
        self.row([5,58,106,160],'Cover Page|Blank Page|Page Break')
        self.tile('Table',167,69,221,149)
        self.row([228,278,327,380,435,490],'Picture|Clip Art|Shapes|SmartArt|Chart')
        self.row([496,552,623,720],'Hyperlink|Bookmark|Cross-reference')
        self.row([727,778,829,891],'Header|Footer|Page Number')
        self.row([898,949,999,1050,1102],'Text Box|Quick Parts|WordArt|Drop Cap')
        self.stack(1103,1228,'Signature Line|Date & Time|Object')
        self.row([1236,1290,1344],'Equation|Symbol')
    def tab2(self):
        self.groups([2,149,506,685,1008,1388],'Themes|Page Setup|Page Background|Paragraph|Arrange')
        self.tile('Themes',5,69,58,149)
        self.stack(59,145,'Colors|Fonts|Effects')
        self.row([152,205,268,324,378],'Margins|Orientation|Size|Columns')
        self.stack(379,502,'Breaks|Line Numbers|Hyphenation')
        self.row([509,578,628,681],'Watermark|Page Color|Page Borders')
        self.tile('Page Setup',485,152,501,167)
        self.tile('Paragraph',983,152,1002,167)
        for side,x,y in [('Left',754,96),('Right',754,123),('Before',918,96),('After',918,123)]:
            inches=x==754
            spin=QDoubleSpinBox(self.p)
            spin.setRange(0,20 if inches else 500)
            spin.setDecimals(2 if inches else 1)
            spin.setSingleStep(.1 if inches else 6)
            spin.setSuffix('″' if inches else ' pt')
            spin.setGeometry(x,y-64,82,26)
            spin.setAccessibleName(side+(' indent' if inches else ' spacing'))
            spin.setStyleSheet('QDoubleSpinBox{font:13px "Liberation Sans";background:#f3f9ff;border:1px solid #9fbad7}')
            spin.setKeyboardTracking(False)
            spin.valueChanged.connect(lambda v,key=side:self.margin(key,v))
            self.spins[side]=spin
        for x,y,width,text in [(690,71,100,'Indent'),(846,71,100,'Spacing'),(692,96,60,'⇥  Left:'),(692,123,60,'⇤  Right:'),(846,96,70,'↕  Before:'),(846,123,70,'↕  After:')]:
            l=QLabel(text,self.p);l.setGeometry(x,y-64,width,23)
            l.setStyleSheet('font:14px "Liberation Sans";color:#214776;background:transparent')
        self.row([1010,1061,1113,1166,1228,1283,1334,1384],'Position|Bring to Front|Send to Back|Text Wrapping|Align|Group|Rotate')
    def tab3(self):
        self.groups([2,188,378,580,802,970,1209],'Table of Contents|Footnotes|Citations & Bibliography|Captions|Index|Table of Authorities')
        self.tile('Table of Contents',5,69,76,149)
        self.stack(77,184,'Add Text|Update Table')
        self.tile('Footnotes',357,152,374,167)
        self.tile('Insert Footnote',191,69,250,149)
        self.stack(251,374,'Insert Endnote|Next Footnote|Show Notes')
        self.tile('Insert Citation',381,69,443,149)
        self.stack(444,576,'Manage Sources|Citation Style|Bibliography')
        from PyQt5.QtWidgets import QComboBox
        self.citation=QComboBox(self.p)
        self.citation.setGeometry(506,30,67,26)
        self.citation.setAccessibleName('Citation style')
        self.citation.addItems(['APA','MLA','Chicago'])
        self.citation.currentTextChanged.connect(lambda v:setattr(self.w,'citation_style',v))
        self.tile('Insert Caption',583,69,636,149)
        self.stack(637,798,'Insert Table of Figures|Update Figures|Cross-reference')
        self.tile('Mark Entry',806,69,853,149)
        self.stack(854,966,'Insert Index|Update Index')
        self.tile('Mark Citation',974,69,1029,149)
        self.stack(1030,1205,'Insert Table of Authorities|Update Authorities')
    def tab4(self):
        self.groups([2,130,362,751,981,1043],'Create|Start Mail Merge|Write & Insert Fields|Preview Results|Finish')
        self.row([6,70,126],'Envelopes|Labels')
        self.row([133,194,271,358],'Start Mail Merge|Select Recipients|Edit Recipient List')
        self.row([365,439,501,554,634],'Highlight Merge Fields|Address Block|Greeting Line|Insert Merge Field')
        self.stack(635,747,'Rules|Match Fields|Update Labels')
        self.tile('Preview Results',754,69,811,149)
        self.row([813,840,868],'First Record|Previous Record',69,96)
        self.row([921,948,976],'Next Record|Last Record',69,96)
        self.stack(814,977,'Find Recipient|Auto Check for Errors',(97,122,149))
        self.record=QSpinBox(self.p);self.record.setGeometry(869,5,51,26)
        self.record.setStyleSheet('font:13px "Liberation Sans";background:#f7fafb')
        self.record.setAccessibleName('Recipient number')
        self.record.setKeyboardTracking(False)
        self.record.valueChanged.connect(lambda n:setattr(self.w,'record',max(0,n-1)))
        self.tile('Finish & Merge',984,69,1039,149)
    def tab5(self):
        self.groups([2,431,659,1056,1248,1398,1481],'Proofing|Comments|Tracking|Changes|Compare|Protect')
        self.row([6,71,130,195,258],'Spelling|Research|Thesaurus|Translate')
        self.stack(259,427,'Translation ScreenTip|Set Language|Word Count')
        self.row([434,497,549,602,655],'New Comment|Delete|Previous|Next')
        self.row([662,729,789],'Track Changes|Balloons')
        self.stack(790,1052,'Display for Review|Show Markup|Reviewing Pane')
        self.row([1059,1109,1162],'Accept|Reject')
        self.stack(1163,1244,'Previous Change|Next Change',(69,108,149))
        self.row([1251,1309,1394],'Compare|Show Source Documents')
        self.tile('Protect Document',1401,69,1477,149)
    def tab6(self):
        self.groups([2,285,521,730,1137,1196],'Document Views|Show/Hide|Zoom|Window|Macros')
        self.row([6,58,126,178,228,281],'Print Layout|Full Screen Reading|Web Layout|Outline|Draft')
        self.stack(288,397,'Ruler|Gridlines|Message Bar')
        self.stack(398,517,'Document Map|Thumbnails')
        self.row([524,574,627],'Zoom|100%')
        self.stack(628,726,'One Page|Two Pages|Page Width')
        self.row([733,784,834,885],'New Window|Arrange All|Split')
        self.stack(888,1057,'View Side by Side|Synchronous Scrolling|Reset Window Position')
        self.tile('Switch Windows',1061,69,1133,149)
        self.tile('Macros',1140,69,1192,149)
