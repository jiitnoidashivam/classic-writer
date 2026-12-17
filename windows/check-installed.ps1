# Run after setup in a Windows test account with a desktop.
$ErrorActionPreference = "Stop"
$base = Join-Path $env:LOCALAPPDATA "Programs\Classic Writer 2.0"
$exe = Join-Path $base "ClassicWriter.exe"
if (!(Test-Path $exe)) {throw "Install Classic Writer 2.0 first."}
$proc = Start-Process -FilePath $exe -PassThru
for ($i=0; $i -lt 60; $i++) {
    Start-Sleep -Milliseconds 500
    $proc.Refresh()
    if ($proc.HasExited) {throw "The launcher exited before the editor opened."}
    if ($proc.MainWindowTitle -match "Document|Untitled") {break}
}
if ($proc.MainWindowTitle -notmatch "Document|Untitled") {throw "Inspect the startup dialog and startup.log."}
Write-Output $proc.MainWindowTitle
[void]$proc.CloseMainWindow()
if (!$proc.WaitForExit(10000)) {throw "The editor did not close normally."}
$env:CW_HOME = $base
$env:QT_PLUGIN_PATH = Join-Path $base "plugins"
$env:TESSDATA_PREFIX = Join-Path $base "ocr\tessdata"
$python = Join-Path $base "python.exe"
& $python -B -c "import diagnostics,pathlib;print(diagnostics.check(pathlib.Path(diagnostics.__file__).resolve().parents[1]))"
if ($LASTEXITCODE -ne 0) {throw "Diagnostics failed."}
