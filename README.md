# Classic Writer 2.0

This is the source for the single Windows installer and the Debian amd64 package. See [BUILD.md](BUILD.md) to rebuild them. If you simply want to run the app, use your operating system’s installer.

- The shared editor starts in [editor.py](editor/pkg/usr/share/classic-writer/editor.py). The same directory contains its document engine, ribbon artwork, Hindi input, fonts, conversion and printing modules.
- [Windows launcher](windows/launch.c), [payload assembly](windows/universal.py) and [installer](windows/single.nsi) handle the Windows package. Setup chooses the runtime for Windows 10/11 x64, Windows 7 SP1 through 8.1 x64 or 32-bit Windows 7 SP1 through 10.
- [Linux launcher](linux/launcher.c) and [Debian package builder](linux/build.py) target amd64 Linux with glibc 2.39 or newer.
- [Tests](editor/tests), [shortcut guide](editor/Shortcuts.md) and [ribbon coverage](editor/Ribbon-coverage.md) describe the current feature set. The editor subdirectory also contains older distribution-based Linux installation scripts. Use the root build guide for the bundled release.

The 32-bit package uses alternative PDF and Markdown converters and imports RTF as plain text. Complex Word and PDF documents may lose formatting. Keep original copies. Windows setup is unsigned and has not been tested on a native Windows desktop.
