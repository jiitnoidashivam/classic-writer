"""Regenerate the reference from the same key bindings used by the editor."""
from collections import defaultdict
from pathlib import Path
import sys

app_dir = Path(__file__).resolve().parents[1] / 'pkg/usr/share/classic-writer'
sys.path.insert(0, str(app_dir))
from editor import QApplication, Editor

app = QApplication([])
window = Editor()
groups = defaultdict(list)
for section, name, keys in window.keyboard.guide:
    groups[section].append((', '.join(keys), name))

groups['Native text editing'].extend([
    ('Left / Right', 'Move one character'), ('Up / Down', 'Move one visual line'),
    ('Ctrl+Left / Right', 'Move by word'), ('Home / End', 'Beginning or end of line'),
    ('Ctrl+Home / End', 'Beginning or end of document'),
    ('Shift + any of the above', 'Extend the selection while moving'),
    ('Backspace / Delete', 'Delete the selection, or the previous / next character'),
    ('Ctrl+Backspace / Delete', 'Delete the previous / next word'),
    ('Tab / Shift+Tab in a table', 'Next / previous cell. Tab in the final cell creates a row.'),
])
groups['Page, ribbon and Hindi input'].extend([
    ('Ctrl+mouse wheel up / down', 'Zoom in / out in ten-percentage-point steps'),
    ('Alt, then F', 'Open the application file menu'),
    ('Alt, then H / N / P / S / M / R / W', 'Home / Insert / Page Layout / References / Mailings / Review / View'),
    ('Esc', 'Cancel tab KeyTips, extended selection, or a pending F2 move or copy'),
    ('Tab / Shift+Tab or Down / Up', 'Cycle through active Hinglish suggestions'),
    ('1 through 9', 'Accept the corresponding visible Hinglish suggestion'),
    ('Space', 'Commit the active Hinglish spelling and insert a space'),
])
parts = ['# Classic Writer 0.6.0 keyboard shortcuts',
         'Click the page before using document shortcuts. **Ctrl+Shift+>** and **Ctrl+Shift+<** change the selection or the size of the next text you type. On a keyboard with > and < on the period and comma keys, hold Ctrl and Shift and press period or comma. From 14 pt, the next larger preset is 16 pt.',
         'A plus sign means hold the keys together. In the ribbon sequences, release Alt before the letter. “Num” means the numeric keypad. Linux desktop shortcuts can take precedence over application shortcuts.']
for section, rows in groups.items():
    table = ['| Shortcut | Action |', '| --- | --- |']
    for key, name in rows:
        table.append(f'| {", ".join(chr(96)+k+chr(96) for k in key.split(", ") if k)} | {name} |')
    parts.extend(['## '+section,'\n'.join(table)])
parts.extend(['## Word 2007 conventions and limits',
    'Ctrl+Shift+C and Ctrl+Shift+V copy and apply character formatting. Ctrl+Alt+V opens Paste Special. Ctrl+Alt+C inserts ©. Ctrl+0 toggles space before the paragraph and Ctrl+Minus inserts a soft hyphen. Use Ctrl+wheel for zoom.',
    'F4 repeats the last keyboard change to bold, italic, underline, font size, paragraph indent or line spacing. Ctrl+Y redoes an undone change. F8 starts extended selection. Subsequent presses select the word, sentence within the current paragraph, paragraph and document. Arrow keys extend the selection while this mode is active.',
    'Go To accepts a page or paragraph number. F7 checks spelling using the selected dictionary. The Styles pane contains Normal and three heading levels. Alt+Shift+Up/Down moves a single ordinary paragraph. The tab KeyTips select tabs and the file menu.',
    'This release has no bindings for Word fields, Track Changes, VBA/macros, grammar checking, thesaurus, column breaks, rectangular selection, moving table rows, split views, or switching between separate application processes.'])
(app_dir / 'SHORTCUTS.md').write_text('\n\n'.join(parts)+'\n')
