from pathlib import Path
from tempfile import TemporaryDirectory
def check(root):
    from PyQt5.QtWidgets import QApplication
    from PyQt5.QtGui import QTextDocument
    from PyQt5.QtPrintSupport import QPrinterInfo
    from files import save,read_docx
    from editor import Editor
    from hindi import suggestions
    from proofing import Dictionary
    from pdf_import import run
    app=QApplication.instance() or QApplication(['ClassicWriter'])
    w=Editor()
    sample='Classic Writer 2.0 हिंदी'
    w.edit.setPlainText(sample)
    with TemporaryDirectory() as folder:
        file=Path(folder)/'check.docx'
        save(file,w.edit.document())
        copy=QTextDocument()
        read_docx(file,copy)
        if sample not in copy.toPlainText():raise ValueError('DOCX round trip failed')
    if not suggestions('panwar') or not Dictionary().spell('hello'):raise ValueError('Dictionary test failed')
    from paths import compact
    if compact():
        import fitz,mistune,striprtf.striprtf
        with fitz.open() as pdf:
            page=pdf.new_page()
            page.insert_text((50,50),'Writer')
            if 'Writer' not in page.get_text():raise ValueError('PDF check failed')
        if not all((root/'ocr/tessdata'/(lang+'.traineddata')).exists() for lang in ('eng','hin')):raise ValueError('OCR data missing')
        return '32-bit editor, DOCX, suggestions, dictionary and PDF tests passed. Printers: '+str(len(QPrinterInfo.availablePrinters()))
    for cmd in [['pandoc','--version'],['pdftohtml','-v'],['pdftoppm','-v'],['tesseract','--list-langs']]:
        data=run(cmd)
        if cmd[0]=='tesseract' and b'hin' not in data:raise ValueError('Missing Hindi OCR data')
    return 'Editor, DOCX, suggestions, spelling and converter startup checks passed. Printers detected: '+str(len(QPrinterInfo.availablePrinters()))
