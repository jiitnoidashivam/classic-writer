import hashlib
import os
import shutil
from pathlib import Path
from PyQt5.QtGui import QFontDatabase,QFont
from PyQt5.QtCore import QStandardPaths
from PyQt5.QtWidgets import QFileDialog,QMessageBox

def font_directory():
    return Path(QStandardPaths.writableLocation(QStandardPaths.GenericDataLocation))/'classic-writer'/'fonts'

def load_fonts():
    if getattr(load_fonts,'done',False):return
    paths=list(Path(__file__).with_name('fonts').glob('*.ttf'))
    if font_directory().is_dir():paths+=list(font_directory().glob('*'))
    # Honor an already mounted Windows installation, including Office fonts there.
    mounts=[Path('/mnt/c'),Path('/mnt/windows')]
    for root in (Path('/media')/os.environ.get('USER',''),Path('/run/media')/os.environ.get('USER','')):
        if root.is_dir():mounts.extend(root.glob('*'))
    for root in mounts:
        folder=root/'Windows/Fonts'
        try:
            for f in folder.iterdir():
                if f.suffix.lower()=='.ttf' and (f.stem.lower().startswith(('times','cour','krdev010','krutidev010','kruti_dev_010','kruti dev 010'))):paths.append(f)
        except OSError:continue
    for path in paths:QFontDatabase.addApplicationFont(str(path))
    QFont.insertSubstitution('Kruti Dev 010','Classic Remington 010')
    QFont.insertSubstitution('Times New Roman','Liberation Serif');QFont.insertSubstitution('Courier New','Liberation Mono')
    load_fonts.done=True

def import_font(window):
    name,_=QFileDialog.getOpenFileName(window,'Add a font to Classic Writer','','Font files (*.ttf *.otf *.TTF *.OTF)')
    if not name:return
    try:
        source=Path(name);font_id=QFontDatabase.addApplicationFont(name);families=QFontDatabase.applicationFontFamilies(font_id)
        if not families:raise ValueError('Qt could not read this font.')
        folder=font_directory();folder.mkdir(parents=True,exist_ok=True)
        target=folder/(hashlib.sha256(source.read_bytes()).hexdigest()+source.suffix.lower())
        if not target.exists():shutil.copyfile(source,target)
        window.populate_fonts();window.input_mode.setCurrentIndex(0);window.format('family',families[0]);window.fonts.setCurrentText(families[0])
    except (OSError,ValueError) as e:QMessageBox.warning(window,'Add font',str(e))
