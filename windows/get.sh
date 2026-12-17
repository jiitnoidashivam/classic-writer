#!/bin/bash
set -e
getfile(){ curl --retry 3 -fsSL "$1" -o "$2"; }
for v in 3.12.10 3.8.10;do getfile https://www.python.org/ftp/python/$v/python-$v-embed-amd64.zip $v.zip & done
getfile https://github.com/oschwartz10612/poppler-windows/releases/download/v24.08.0-0/Release-24.08.0-0.zip poppler.zip &
getfile https://github.com/tesseract-ocr/tesseract/releases/download/5.5.0/tesseract-ocr-w64-setup-5.5.0.20241111.exe tess.exe &
getfile https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/hin.traineddata hin.traineddata &
for f in hi_IN.dic hi_IN.aff README_hi_IN.txt; do getfile https://raw.githubusercontent.com/LibreOffice/dictionaries/master/hi_IN/$f "$f" & done
for v in 38 312; do runtime=14.34.31931; if [ "$v" = 312 ];then runtime=14.51.36231;fi; pip download --platform win_amd64 --python-version $v --no-deps --only-binary=:all: -d $v PyQt5==5.15.11 PyQt5-Qt5==5.15.2 PyQt5-sip==12.15.0 Pillow==10.4.0 spylls==0.1.7 olefile==0.47 msvc-runtime==$runtime >pip$v.log 2>&1 & done
pip download --platform win_amd64 --python-version 312 --no-deps --only-binary=:all: -d extra pypandoc_binary==1.13 >extra.log 2>&1 &
wait
getfile https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/eng.traineddata eng.traineddata
sha256sum -c "$(dirname "$0")/inputs.sha256"
7z x -otess tess.exe -y
getfile https://www.python.org/ftp/python/3.8.10/python-3.8.10-embed-win32.zip x86.zip
pip download --platform win32 --python-version 38 --no-deps --only-binary=:all: -d x86 PyQt5==5.15.11 PyQt5-Qt5==5.15.2 PyQt5-sip==12.15.0 Pillow==10.4.0 spylls==0.1.7 olefile==0.47 PyMuPDF==1.22.5 mistune==3.0.2 striprtf==0.0.26
sha256sum -c "$(dirname "$0")/x86.sha256"
