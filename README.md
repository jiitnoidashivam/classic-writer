# Classic Writer 0.3

A standalone Qt word processor for graphical Debian-family Linux systems. Install or upgrade with `sudo apt install ./classic-writer_0.3.0_all.deb`. Launch with `classic-writer`. The package uses Python, the distribution's Qt 5 bindings (Qt 5.15 or newer), Hunspell and an English dictionary. Other installed Hunspell dictionaries appear under Review → Set Language.

## Ribbon

Home, Insert, Page Layout, References, Mailings, Review and View follow the familiar 2007 tab sequence. Selecting a table cell exposes Design and Layout. Placing the caret after an inline picture exposes Format. Narrow windows can scroll the ribbon horizontally. The application menu includes recent files, Save As, print preview, document properties and font options. Disabled actions indicate unavailable features. Alt+F opens the application menu. Alt+H/N/P/S/M/R/W selects a main tab.

## Supported editing

- Character and paragraph formatting, two heading levels, bullets, numbering, line spacing, indentation and format painter. Click Format Painter, select destination text, then click it again.
- Rectangular single-level tables with insertion and deletion of rows or columns, cell shading, and inline pictures with proportional resizing.
- External hyperlinks on selected text, manually inserted page breaks, plain headers/footers, a footer page-number field, page size, orientation and equal margins in DOCX.
- Static tables of contents from applied headings, captions, author-year citations with a local source list and generated bibliography, and plain-text footnotes and endnotes. Hover over note markers to read the text.
- Anchored text comments, local dictionary spell checking, word count and a line-by-line comparison of two documents' text.
- CSV mail merge. Select a UTF-8 CSV with a header row, insert fields, preview individual recipients and choose Finish & Merge to save a ZIP with a separate DOCX per recipient.
- Print or export the Qt editing surface to PDF. Full Screen Reading closes with Escape.

## Compatibility

The DOCX filters preserve a supported subset. Imported files require a separate output filename. The screen uses a continuous sheet. Headers, footer fields, explicit page layout and notes are represented in DOCX and can render differently in Qt printing or on screen. TOCs and bibliographies are inserted as text snapshots. The citations use a basic author-year style. Table merges, nested tables, floating pictures, precise pagination, tracked changes, equations, SmartArt, charts, macros, legacy DOC and the complete Word shortcut and format set remain outside this release. Complex documents can lose unsupported content in exported copies.

## Build and test

Run `dpkg-deb --root-owner-group --build pkg classic-writer_0.3.0_all.deb` in this source folder. After installing dependencies, run both GUI tests:

    QT_QPA_PLATFORM=offscreen /usr/bin/python3 -B tests/check.py
    QT_QPA_PLATFORM=offscreen /usr/bin/python3 -B tests/features.py
