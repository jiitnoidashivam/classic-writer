"""Original small vector toolbar illustrations."""
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap,QIcon
from PyQt5.QtSvg import QSvgRenderer
from PyQt5.QtGui import QPainter
FIGURES={
'Application':'<path d="M4 5l11 2v10L4 14z" fill="#efa649" stroke="#ac773b"/><path d="M17 7l11-3v10l-11 3z" fill="#70a9c6" stroke="#547f9e"/><path d="M4 17l11 3v9L4 25z" fill="#df7972" stroke="#aa5850"/><path d="M17 20l11-4v10l-11 3z" fill="#98bc77" stroke="#698f53"/>',
'Paste':'<rect x="6" y="5" width="17" height="23" rx="2" fill="#eec46a"/><rect x="10" y="3" width="9" height="5" rx="1" fill="#93a8b8"/><path d="M14 12h12l3 4v13H14z" fill="#fffdf6"/><path d="M17 19h9m-9 4h9" stroke="#8fabc4"/>',
'Cut':'<path d="M9 24L24 5 15 22 7 5" fill="#e1e8ee"/><g fill="#5c9ed3"><circle cx="9" cy="24" r="4"/><circle cx="18" cy="24" r="4"/></g>',
'Copy':'<path d="M5 4h14l3 4v16H5z" fill="#dddde8"/><path d="M11 9h13l4 4v16H11z" fill="#fbffff"/><path d="M15 16h9m-9 4h9m-9 4h6" stroke="#88a6c6"/>',
'Find':'<circle cx="13" cy="13" r="8" fill="#cde9f8"/><path d="m19 19 9 9" stroke="#44749d" stroke-width="5"/>',
'Replace':'<path d="M4 8h19l-4-4m4 4-4 4M28 23H9l4-4m-4 4 4 4" fill="none" stroke="#58875a" stroke-width="3"/>',
'Font color':'<text x="7" y="23" font-size="25" font-family="serif" stroke="none" fill="#222">A</text><path d="M3 28h26" stroke="#b72b34" stroke-width="4"/>',
'Highlight':'<path d="m5 22 14-15 6 6-15 14-7 1z" fill="#f7d548"/><path d="m17 8 4-5 7 7-4 5z" fill="#46494b"/>',
'Undo':'<path d="M6 14 12 7v5q13-5 15 10-6-10-15-5v5z" fill="#628fb7"/>',
'Redo':'<path d="m26 14-6-7v5Q7 7 5 22q6-10 15-5v5z" fill="#628fb7"/>',
}
for name,widths in [('Left',[22,14,22,13]),('Right',[22,14,22,13]),('Center',[22,12,22,12]),('Justify',[22]*4)]:
    paths=[]
    for i,w in enumerate(widths):
        x=5 if name in ('Left','Justify') else (32-w)//2 if name=='Center' else 27-w
        paths.append(f'<path d="M{x} {7+5*i}h{w}" stroke="#374d65" stroke-width="2.5"/>')
    FIGURES[name]=''.join(paths)

def icon(name):
    data=('<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 32 32"><g stroke="#546779" stroke-width="1.2" stroke-linejoin="round" stroke-linecap="round">'+FIGURES[name]+'</g></svg>').encode()
    pix=QPixmap(32,32);pix.fill(Qt.transparent);p=QPainter(pix);QSvgRenderer(data).render(p);p.end();return QIcon(pix)
