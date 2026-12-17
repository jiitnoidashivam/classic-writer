"""Flatten the selected sheets locally before submitting one CUPS job."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
from PyQt5.QtGui import QImage,QPainter,QPageLayout
from PyQt5.QtPrintSupport import QPrinter

def pdf_device(device,path):
    p=QPrinter(QPrinter.HighResolution)
    p.setOutputFormat(QPrinter.PdfFormat)
    p.setResolution(300)
    p.setOutputFileName(str(path))
    p.setPageSize(device.pageLayout().pageSize())
    p.setPageOrientation(device.pageLayout().orientation())
    p.setFullPage(True)
    return p

def convert_page(source,index,folder,dpi):
    from PIL import Image
    stem=Path(folder)/'page'
    fn=stem.with_suffix('.ppm')
    fn.unlink(missing_ok=True)
    from paths import tool,compact
    if compact():
        from compact_pdf import raster
        raster(source,index,stem,dpi)
        with Image.open(fn) as im:return fn,im.convert('L').getextrema()[0]>=250
    result=subprocess.run([tool('pdftoppm'),'-f',str(index),'-l',str(index),'-singlefile',
        '-r',str(dpi),str(source),str(stem)],creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0),capture_output=True,timeout=90)
    if result.returncode or not fn.exists():
        raise RuntimeError('Could not rasterize sheet '+str(index)+'. '+result.stderr.decode(errors='replace')[:240])
    with Image.open(fn) as im:
        blank=im.convert('L').getextrema()[0]>=250
    return fn,blank

def flatten(device,source,target,groups):
    p=pdf_device(device,target)
    rect=p.pageLayout().fullRectPixels(300)
    dpi=min(300,int(300*(16000000/(rect.width()*rect.height()))**.5))
    if dpi<60:raise ValueError('Use normal printing for this large paper size.')
    painter=QPainter()
    if not painter.begin(p):raise RuntimeError('Could not start image printing.')
    try:
        for i,group in enumerate(groups,1):
            path,blank=convert_page(source,i,target.parent,dpi)
            if blank and group:
                raise ValueError(f'Sheet {i} appears blank. Nothing sent. Check Print Preview or turn off Print as image for intentional blank sheets.')
            img=QImage(str(path))
            if img.isNull():raise ValueError('Could not decode the sheet image.')
            if i>1 and not p.newPage():raise RuntimeError('Could not create the next sheet.')
            painter.drawImage(rect,img)
            del img
    finally:ok=painter.end()
    if not ok:raise RuntimeError('Failed to finish the image print job.')
    for i,group in enumerate(groups,1):
        if group and convert_page(target,i,target.parent,min(dpi,96))[1]:
            raise ValueError(f'Final sheet {i} appears blank. Nothing sent.')

def submit_images(device,doc,groups,n,fit,queue):
    from printing import render
    if not queue:raise ValueError('Select a printer first.')
    with TemporaryDirectory(prefix='writer-print-') as folder:
        source=Path(folder)/'layout.pdf'
        target=Path(folder)/'sheets.pdf'
        render(pdf_device(device,source),doc,groups,n,fit)
        flatten(device,source,target,groups)
        if __import__('sys').platform=='win32':
            return windows_sheets(device,target,len(groups))
        media=device.pageLayout().pageSize().key()
        sides={QPrinter.DuplexNone:'one-sided',QPrinter.DuplexLongSide:'two-sided-long-edge',
               QPrinter.DuplexShortSide:'two-sided-short-edge'}.get(device.duplex())
        args=['lp','-d',queue,'-t',device.docName() or 'Classic Writer','-n','1','-o','number-up=1']
        if media:args.extend(['-o','media='+media])
        if sides:args.extend(['-o','sides='+sides])
        if device.colorMode()==QPrinter.GrayScale:args.extend(['-o','print-color-mode=monochrome'])
        try:result=subprocess.run(args+[str(target)],capture_output=True,timeout=120)
        except FileNotFoundError:
            from cups_submit import send
            return send(args+[str(target)])
        except subprocess.TimeoutExpired:raise RuntimeError('CUPS response timed out. Check the print queue before retrying.')
        if result.returncode:raise RuntimeError(result.stderr.decode(errors='replace')[:480] or 'CUPS rejected the job.')
        return result.stdout.decode(errors='replace').strip()

def windows_sheets(device,target,count):
    device.setFullPage(True)
    painter=QPainter()
    if not painter.begin(device):raise RuntimeError('Unable to start the Windows print job.')
    try:
        rect=device.pageLayout().fullRectPixels(device.resolution())
        for i in range(1,count+1):
            path,_=convert_page(target,i,target.parent,300)
            image=QImage(str(path))
            if image.isNull():raise RuntimeError('Could not load the rendered page.')
            if i>1 and not device.newPage():raise RuntimeError('The printer rejected a page.')
            painter.drawImage(rect,image)
    except Exception:
        device.abort()
        raise
    finally:ok=painter.end()
    if not ok:raise RuntimeError('Windows could not finish spooling the job.')
    return 'Submitted to the Windows print queue'
