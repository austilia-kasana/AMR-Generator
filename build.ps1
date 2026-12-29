# Build the desktop tool outside the EU4 user folder. No upload.
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    python -B -m unittest discover -s src/tests -q
    if ($LASTEXITCODE -ne 0) { throw 'Tests failed' }
    $work = Join-Path $PSScriptRoot 'build'
    $dist = Join-Path $PSScriptRoot 'dist'
    python -B -m PyInstaller --onefile --windowed --noconfirm --log-level WARN --name AMR_Generator --workpath $work --specpath $work --distpath $dist --add-data "$PSScriptRoot/src/charmap.json;." --add-data "$PSScriptRoot/src/tutorial;tutorial" src/amr_app.py
    if ($LASTEXITCODE -ne 0) { throw 'Build failed' }
} finally {
    Pop-Location
}
