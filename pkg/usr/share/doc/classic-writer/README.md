# Classic Writer 0.6.1

A standalone Qt word processor for graphical Debian-family Linux systems. Install or upgrade with `sudo apt install ./classic-writer_0.6.1_all.deb`. Launch with `classic-writer`. The package uses Python, the distribution's Qt 5 bindings (Qt 5.15 or newer), Hunspell and an English dictionary. Other installed Hunspell dictionaries appear under Review → Set Language.

Press **F1** while editing to read the keyboard reference. The same guide is included at `pkg/usr/share/classic-writer/SHORTCUTS.md` in the source archive.

## Reading and typing

New documents use 14 pt by default. The document view at 100% has a 1.4× display scale. Zoom ranges from 40% to 400% and leaves the document's point sizes alone. Ctrl+Shift+period or Ctrl+Shift+comma moves through standard type sizes for the selection or subsequent typing. Writer Options saves your preferred family and size for new documents.

A4 is the default. Page Layout → Size also offers A3, A5, A6, Letter, Legal, Tabloid, Executive and ISO B5. Text flows onto successive paper-sized sheets. Ctrl+Enter starts a new page. Page count can vary between different rendering engines.

The typing selector is in the bottom status bar. In Hinglish mode, type namaste aap kaise ho for नमस्ते आप कैसे हो. Suggestions are offline and rule-based. The live choice strip under the ribbon displays ranked spellings. Click a choice or press its number to select it. Tab or Up/Down cycles; Space accepts and continues. Explicit selections are remembered locally per Roman spelling. For panwar, the strip includes पंवार, पँवार and पंवर. The local Hindi dictionary is installed as a Debian dependency. This is an independent input method and does not use Google services.

The Remington typing mode converts common Kruti Dev key sequences to Unicode, including ueLrs → नमस्ते and fganh → हिंदी. For a legacy document that needs Latin-encoded keystrokes, switch to English and choose Kruti Dev 010 in the font list. When the original face is unavailable, the app displays its bundled Classic Remington 010 substitute. This original derivative of OFL-licensed Noto Serif Devanagari implements common legacy strokes and cluster shapes. Unusual ligatures and the appearance differ from the original. Unicode mode is better for copying into messaging apps.

Times New Roman and Courier New use the original fonts when present, otherwise the bundled Liberation Serif and Liberation Mono. The app also registers fonts from common mounted Windows font folders. Add font… imports an existing licensed TTF/OTF into the app without administrator access. Document recipients need their own matching fonts for identical appearance.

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

The DOCX filters preserve a supported subset. Imported files require a separate output filename. The editing surface uses paper-sized pages with visible boundaries. Headers, footer fields, explicit page layout and notes are represented in DOCX and can render differently in Qt printing or on screen. TOCs and bibliographies are inserted as text snapshots. Citation styles are simplified. Table merges, nested tables, floating pictures, precise pagination, tracked changes, editable equations, SmartArt, editable charts, macros, legacy DOC and the complete Word shortcut and format set remain outside this release. Complex documents can lose unsupported content in exported copies.

## Build and test

Run `dpkg-deb --root-owner-group --build pkg classic-writer_0.6.1_all.deb` in this source folder. After installing dependencies, run the GUI tests:

    QT_QPA_PLATFORM=offscreen /usr/bin/python3 -B tests/check.py
    QT_QPA_PLATFORM=offscreen /usr/bin/python3 -B tests/features.py
    QT_QPA_PLATFORM=offscreen /usr/bin/python3 -B tests/readability.py

Bundled font update: corrected glyph advance widths for composed syllables and added the द्य mapping. The screenshot regression test measures legacy-font output against its Unicode master across 12 words. Run with QT_QPA_PLATFORM=offscreen /usr/bin/python3 -B tests/hindi_spacing.py.

## Ribbon in 0.6.1

See Ribbon-coverage.md for available commands and limitations. Keep the ribbon directory beside editor.py and install qt5-image-formats-plugins for WebP. The button artwork comes from seven supplied Word screenshots and is excluded from the MIT license. Run all six test scripts with the following command.

    for test in tests/*.py; do QT_QPA_PLATFORM=offscreen /usr/bin/python3 -B "$test" || exit 1; done
