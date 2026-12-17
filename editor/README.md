# Classic Writer 2.0

A standalone Qt word processor for graphical Debian-family Linux systems. Install or upgrade with `sudo apt install ./classic-writer_2.0.0-1_all.deb`. Launch with `classic-writer`. The package uses Python, the distribution's Qt 5 bindings (Qt 5.15 or newer), Hunspell and an English dictionary. Other installed Hunspell dictionaries appear under Review → Set Language.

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

The DOCX filters preserve a supported subset. Imported files require a separate output filename. The editing surface uses paper-sized pages with visible boundaries. Headers, footer fields, explicit page layout and notes are represented in DOCX and can render differently in Qt printing or on screen. TOCs and bibliographies are inserted as text snapshots. Citation styles are simplified. Table merges, nested tables, floating pictures, precise pagination, tracked changes, editable equations, SmartArt, editable charts, macros, fully formatted legacy DOC and the complete Word shortcut and format set remain outside this release. Complex documents can lose unsupported content in exported copies.

## Build and test

Run `dpkg-deb --root-owner-group --build pkg classic-writer_2.0.0-1_all.deb` in this source folder. After installing dependencies, run the GUI tests:

    QT_QPA_PLATFORM=offscreen /usr/bin/python3 -B tests/check.py
    QT_QPA_PLATFORM=offscreen /usr/bin/python3 -B tests/features.py
    QT_QPA_PLATFORM=offscreen /usr/bin/python3 -B tests/readability.py

Bundled font update: corrected glyph advance widths for composed syllables and added the द्य mapping. The screenshot regression test measures legacy-font output against its Unicode master across 12 words. Run with QT_QPA_PLATFORM=offscreen /usr/bin/python3 -B tests/hindi_spacing.py.

## Ribbon in 0.7

See Ribbon-coverage.md for available commands and limitations. Keep the ribbon directory beside editor.py and install qt5-image-formats-plugins for WebP. The ribbon and dialog icons use supplied Word screenshots and are excluded from the MIT license. Run all nine test scripts with the following command.

    for test in tests/*.py; do QT_QPA_PLATFORM=offscreen /usr/bin/python3 -B "$test" || exit 1; done

## Office menu and printing in 0.7

This release builds on the Linux 0.7 editor. The Debian version is 2.0.0-1. Run `bash install.sh` from the extracted source directory for a local package build and install. Run it as your normal user. It uses sudo only for apt. Tests require poppler-utils for pdfinfo and pdftotext.

- Click the round button or press Alt, F. Click the arrow beside Print to open the submenu or click the label to open Print directly. Quick Print submits to your default system printer. Pin up to 17 recent entries. Send opens a local mail draft with a saved attachment. Publish offers local copies and PDF export. Close starts an empty document. Exit Word requests closure of all editor windows.
- Word Options starts on Display. Use Popular for default font settings and Trust Center for local history. Tab characters and spaces share a Qt setting. Hiding white space reduces the boundary line between pages. Unimplemented features appear disabled.
- Connect a USB printer or join the network of your Wi-Fi or Ethernet printer. Open Linux Settings → Printers and add it if necessary. CUPS and a compatible driver or driverless IPP service are required. An existing configured print server can also provide queues. Find Printer checks the system list and offers the desktop setup utility. The list refreshes every six seconds while the dialog is active. Recheck the selected printer and Print to file after plugging in a device.
- Ctrl+P opens Print. Properties opens the Qt printer settings for the chosen device. The main dialog controls the page range and copy count. Physical sizes depend on what the queue advertises. Use Page Layout → Size and choose the matching loaded paper. The Scale control can fit to another size. Nonprintable margins, borderless printing, automatic duplex and quality settings depend on the printer and driver.
- Manual duplex submits front sides first. For one copy, wait for them to finish, reload the paper in the orientation specified by your printer, then choose which front sheet feeds first. Test with two sheets before printing a long document. Cancel at this stage skips the backs. A submitted print job must be cancelled in the system queue.
- Selection printing repaginates selected content. Ranges accept page numbers and commas, including descending ranges, not section codes. PDF output uses all standard Qt paper presets. The preview shows document pages before multiple-page imposition. Page borders, line numbers and watermark remain display-only. The background option controls solid page color. No separate background-image tool is included.
- Test coverage includes offscreen Qt dialogs and generated PDFs. Device discovery and physical output require testing against your own printer.

## Opening and converting files in 0.8

Press Ctrl+O, select the file and wait for the conversion window to close. Check the status bar for import notes. Edit normally. Ctrl+S opens a Save dialog suggesting a new .docx file beside your original. Save a copy with a new name if a DOCX already exists. Only TXT opens in place. For TXT conversion use Save As → Word Document. The import runs locally in a separate process. Temporary files are removed when the import ends.

| Input | What to expect |
| --- | --- |
| PDF with text | Editable text, basic fonts, colors, inline pictures, detected rectangular tables and manual page breaks |
| Scanned PDF | Tesseract attempts OCR on pages without text that appear to be scans. Check all names, Hindi vowel marks and numbers. A scan may remain an image if OCR cannot read it. |
| ODT | Paragraphs, basic emphasis, tables and common embedded images |
| RTF and Markdown | Pandoc converts supported formatting through sanitized HTML |
| HTML and HTM | Basic formatting and tables, with embedded data images. Linked files and remote images are skipped. |
| CSV and TSV | UTF-8 data in an editable table. Maximum 100 columns and 50,000 cells. |
| PNG, JPEG, BMP and WebP | An inserted picture in a new document |
| DOC | Plain text using optional Antiword. Encrypted or incompatible files may fail. |
| DOCX and UTF-8 TXT | Existing editor support |

PDF conversion reconstructs a reading order. Compare with the original before sharing. Rotated text, tight columns, equations, vector graphics, background layers, mixed paper sizes, irregular grids and merged cells can shift or disappear. OCR on full-page scans prioritizes recognized words over background artwork. Each recognized table is a Word table, with no live spreadsheet formulas. Conversion inputs are limited to 160 MB. No password prompt is available for locked PDFs.

The Debian package installs Poppler, Pillow, Pandoc and Tesseract with English. For Hindi recognition and old Word files, install the recommended packages with `sudo apt install tesseract-ocr-hin antiword`. Source tests additionally use python3-reportlab and fonts-dejavu-core.

## Printing workaround in 1.0

Use Ctrl+P and select Print as image. This is enabled initially for queues identified as Epson. For a first test select Pages and enter 1. This mode renders intermediate PDF pages locally, flattens them at up to 300 dpi and checks the final sheets before calling lp for the chosen queue. CUPS confirmation means the queue accepted the job. Printer hardware and ink output are not monitored. Unexpected blank sheets stop the batch. Turn this option off to print intentionally blank sheets, very pale artwork or to use the normal driver-specific Qt path. Other than paper, duplex, grayscale and the editor's own pagination options, this mode uses queue defaults. Use Ctrl+P rather than the separate Qt preview printer button to access it.
