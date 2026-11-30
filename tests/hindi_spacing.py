from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from zipfile import ZipFile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pkg/usr/share/classic-writer'))
from editor import Editor,QApplication,Qt
from PyQt5.QtGui import QFont,QTextLayout,QTextDocument
from PyQt5.QtCore import QSettings
from PyQt5.QtTest import QTest
from files import save,read_docx
from hindi import remington
app=QApplication([]);app.setStyle('Fusion')
pairs=[('fodkl','विकास'),("f'koe",'शिवम'),("f'ko",'शिव'),("f'k{kk",'शिक्षा'),('Hkxoku','भगवान'),('fo|ky;','विद्यालय'),('fgUnh','हिन्दी'),('ikuh','पानी'),('fdrkc','किताब'),('ifjokj','परिवार'),('ekrk','माता'),('firk','पिता')]
def width(text,family):
    font=QFont(family);font.setPixelSize(100);layout=QTextLayout(text,font)
    layout.beginLayout();line=layout.createLine();line.setLineWidth(10000);layout.endLayout()
    return line.horizontalAdvance()
with TemporaryDirectory() as temp:
    QSettings.setPath(QSettings.NativeFormat,QSettings.UserScope,temp)
    win=Editor();win.resize(1320,760);win.show();app.processEvents()
    win.input_mode.setCurrentIndex(2)
    for raw,word in pairs:
        assert remington(raw)==word
        assert abs(width(raw,'Classic Remington 010')-width(word,'Noto Serif Devanagari'))<0.2,(raw,word)
        QTest.keyClicks(win.edit,raw+' ');assert win.edit.toPlainText().endswith(word+' ')
    win.edit.setPlainText('');win.input_mode.setCurrentIndex(1)
    QTest.keyClicks(win.edit,'panwar');app.processEvents()
    assert win.choice_bar.isVisible() and win.edit.toPlainText()=='पंवार'
    assert all(w in win.edit.options for w in ('पंवार','पँवार','पंवर'))
    if '--preview' in sys.argv:
        win.edit.setPlainText('');win.input_mode.setCurrentIndex(0);win.pick_family('Classic Remington 010')
        for i,(raw,word) in enumerate(pairs):
            QTest.keyClicks(win.edit,raw)
            if (i+1)%4:QTest.keyClicks(win.edit,'   ')
            else:QTest.keyClick(win.edit,Qt.Key_Return)
        QTest.keyClick(win.edit,Qt.Key_Return);win.input_mode.setCurrentIndex(1)
        QTest.keyClicks(win.edit,'panwar');app.processEvents();win.grab().save('classic-writer-0.5.0-preview.png')
    QTest.mouseClick(win.choice_buttons[1],Qt.LeftButton);assert win.edit.toPlainText().endswith('पँवार')
    QTest.keyClicks(win.edit,' panwar');assert win.edit.previous=='पँवार'
    idx=win.edit.options.index('पंवार');QTest.keyClicks(win.edit,str(idx+1))
    assert win.edit.toPlainText().endswith('पँवार पंवार') and not win.choice_bar.isVisible()
    QTest.keyClicks(win.edit,' kam');QTest.keyClick(win.edit,Qt.Key_Down);QTest.keyClick(win.edit,Qt.Key_Space)
    assert win.edit.toPlainText().endswith('कम ')
    path=Path(temp)/'Hindi.docx';save(path,win.edit.document());doc=QTextDocument();read_docx(path,doc)
    assert doc.toPlainText()==win.edit.toPlainText()
    win.edit.document().setModified(False);win.close()
print('Passed 12 legacy spacing comparisons, Remington typing, live choices, click, numeric and arrow selection, local learning and DOCX round trip.')
