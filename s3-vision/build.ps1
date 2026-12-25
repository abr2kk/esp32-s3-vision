$ErrorActionPreference='Stop'
Push-Location $PSScriptRoot
try {
    $py=if($env:S3_VISION_PYTHON){$env:S3_VISION_PYTHON}else{'.venv\Scripts\python.exe'}
    & $py -c "from PySide6.QtWidgets import QApplication;from studio import logo;app=QApplication([]);assert logo().save('icon.ico')"
    if($LASTEXITCODE){throw 'icon failed'}
    & $py -m PyInstaller --noconfirm --windowed --onedir --name S3VisionP6_4 --icon icon.ico --add-data "board:board" --add-data "examples_p1:examples_p1" --add-data "examples_p2:examples_p2" --add-data "examples_p6:examples_p6" --add-data "examples_api:examples_api" --add-data "examples_fast:examples_fast" --add-data "templates:templates" --exclude-module tkinter studio.py
    if($LASTEXITCODE){throw 'build failed'}
} finally {Pop-Location}
