from pathlib import Path
import os
def dictionaries():
    if os.getenv('CW_HOME'):yield Path(os.environ['CW_HOME'])/'hunspell'
    yield Path('/usr/share/hunspell')
def dictionary_files(pattern):
    return [f for d in dictionaries() for f in d.glob(pattern)]

def tool(name):
    if os.name!='nt':return name
    folder={'pandoc':'pandoc','tesseract':'ocr','pdftohtml':'poppler/bin','pdftoppm':'poppler/bin'}[name]
    return str(Path(os.environ['CW_HOME'])/folder/(name+'.exe'))

def compact():
    return bool(os.getenv('CW_HOME')) and (Path(os.environ['CW_HOME'])/'x86.flag').is_file()
