"""Generate the OFL Classic Remington font from the bundled Noto master.
Build dependency: python3-fonttools and PyQt5. Run with QT_QPA_PLATFORM=offscreen.
Legacy document characters stay intact; selected Remington clusters use Latin
required ligatures with outlines shaped from their Unicode equivalents.
"""
import itertools
import os
import sys
from pathlib import Path
from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QFont,QFontDatabase,QTextLayout
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString

root=Path(__file__).resolve().parents[1]/'pkg/usr/share/classic-writer'
sys.path.insert(0,str(root))
from hindi import KEYS,remington
app=QApplication([])
source=root/'fonts/NotoSerifDevanagari-Regular.ttf'
QFontDatabase.addApplicationFont(str(source));face=TTFont(source)
font=QFont('Noto Serif Devanagari');font.setPixelSize(face['head'].unitsPerEm);font.setHintingPreference(QFont.PreferNoHinting)
cmap=face.getBestCmap().copy();glyphs=face['glyf'];metrics=face['hmtx'];order=face.getGlyphOrder()[:]
family='Classic Remington 010'
for entry in face['name'].names:
    text={1:family,2:'Regular',3:'ClassicRemington010-Regular-1.1',4:family,6:'ClassicRemington010-Regular',16:family,17:'Regular'}.get(entry.nameID)
    if text:entry.string=text.encode(entry.getEncoding())
for table in ('GSUB','GPOS','GDEF','DSIG'):
    if table in face:del face[table]
def legacy_name(key):return 'rem'+''.join('%04x'%ord(c) for c in key)
def synth(key):
    name=legacy_name(key);text=remington(key);pen=TTGlyphPen(glyphs)
    if len(text)==1 and ord(text) in cmap:
        component=cmap[ord(text)];pen.addComponent(component,(1,0,0,1,0,0));width=metrics[component][0]
    else:
        lay=QTextLayout(text,font);lay.beginLayout();line=lay.createLine();line.setLineWidth(1e6);lay.endLayout();width=round(line.horizontalAdvance())
        for run in lay.glyphRuns():
            for gid,pos in zip(run.glyphIndexes(),run.positions()):
                if gid<len(initial):pen.addComponent(initial[gid],(1,0,0,1,round(pos.x()),round(line.ascent()-pos.y())))
    glyph=pen.glyph();glyphs[name]=glyph;glyph.recalcBounds(glyphs)
    metrics[name]=(max(0,width),getattr(glyph,'xMin',0));order.append(name)
    return name
initial=order[:]
singles={key for key in KEYS if len(key)==1}
for key in sorted(singles):
    name=synth(key)
    for tab in face['cmap'].tables:
        if tab.isUnicode():tab.cmap[ord(key)]=name
bases=[k for k,v in KEYS.items() if len(v)==1 and 'क'<=v<='ह' and all(c in singles for c in k)]
halves=[k for k,v in KEYS.items() if len(k)==1 and v.endswith('्') and k!='Z']
sequences={k for k in KEYS if len(k)>1 and all(c in singles for c in k)}
for base in bases:
    for mark in ('k','h','q','w','s','S','ks','kS','a','Z'):
        sequences.add(base+mark)
    sequences.update(('f'+base,'f'+base+'a'))
    for half in halves:sequences.add(half+base)
sequences.update(('Lr','Lrs','ueLrs','fganh'))
rules=[]
for key in sorted(sequences,key=lambda k:(-len(k),k)):
    name=synth(key);rules.append('sub '+' '.join(map(legacy_name,key))+' by '+name+';')
face.setGlyphOrder(order)
addOpenTypeFeaturesFromString(face,'languagesystem DFLT dflt; languagesystem latn dflt; feature rlig { '+' '.join(rules)+' } rlig;')
face.save(root/'fonts/ClassicRemington010-Regular.ttf')
