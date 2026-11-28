# Classic Writer 0.2

Standalone Qt 5 desktop word processor for Debian-family graphical installations with Python 3, PyQt5 and QtSvg. Install with sudo apt install ./classic-writer_0.2.0_all.deb, then run classic-writer. Installing over 0.1 upgrades the launcher. It never starts LibreOffice. Existing documents and recovery profiles are retained.

**How to install it-
cd classic-writer-0.2.0
dpkg-deb --root-owner-group --build pkg classic-writer_0.2.0_all.deb
sudo apt install ./classic-writer_0.2.0_all.deb**

The editor has a blue ribbon, quick-access controls, font and paragraph formatting, paragraph presets, find and replace, word counts, page margins, PDF export and printing. The editing surface is a continuous sheet. The ruler is a visual guide. The DOCX reader/writer implements ordinary paragraphs, runs, inline character formatting and alignment. Imported DOCX files require Save As to a different filename. Headers, lists, fields, tracked changes, comments, themes, inherited styles and other advanced structures do not round-trip. Files containing tables, images or embedded objects are rejected. Text output uses UTF-8. Page margins apply uniformly. The app lacks Word's complete pagination, recovery, ribbon and shortcut system. Save regularly.

Build from this folder with dpkg-deb --root-owner-group --build pkg classic-writer_0.2.0_all.deb. Run the interactive-widget test with QT_QPA_PLATFORM=offscreen /usr/bin/python3 -B tests/check.py.
