param([ValidateSet('Flow','YOLO','Preview','Install','Update','InstallPreview','UpdatePreview')][string]$Mode='Flow', [string]$Port='COM10')
throw 'Historical partition layout only. Disabled to protect S3 Vision P6 and its filesystem.'
$ErrorActionPreference='Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    $python = '..\esp32s3-cam\private\builder\Scripts\python.exe'
    $tool = "$env:LOCALAPPDATA\Arduino15\packages\esp32\tools\esptool_py\5.3.1\esptool.exe"
    $board = & $python -c "from serial.tools.list_ports import comports;print(next((p.device for p in comports() if p.serial_number=='CONFIGURE_BOARD_SERIAL' and p.vid==0x303a and p.pid==0x1001),''))"
    if ($LASTEXITCODE -or !$board -or $board -ne $Port) {throw "Expected configured ESP32-S3 on $Port, found '$board'."}
    $sel = 'private\select-flow.bin'
    $image = 'private\b\s3flow.bin'
    $table = 'private\b\partition_table\partition-table.bin'
    $preview = '..\esp32s3-cam\private\build\CameraWeb.ino.bin'
    $previewSel = 'private\select-preview.bin'
    if ($Mode -in 'Install','Update','InstallPreview','UpdatePreview') {
        & $python prepare.py
        if ($LASTEXITCODE) {throw 'Check the backup and firmware layout'}
    }
    if (($Mode -in 'InstallPreview','UpdatePreview') -and (Get-FileHash -LiteralPath $preview).Hash -ne 'DD883125FCC55CC31637B2683494E9757E335CA5904C27899D6E97334990EC1D') {
        throw 'Unexpected CameraWeb firmware'
    }
    $opts = @('--chip','esp32s3','--port',$Port,'--baud','460800','--after','watchdog-reset')
    switch ($Mode) {
        'InstallPreview' { & $tool @opts write-flash 0x8000 $table 0x610000 $previewSel 0x920000 $preview }
        'UpdatePreview' { & $tool @opts write-flash 0x920000 $preview }
        'Preview' { & $tool @opts write-flash 0x610000 $previewSel }
        'Install' { & $tool @opts write-flash 0x8000 $table 0x610000 $sel 0x620000 $image }
        'Update'  { & $tool @opts write-flash 0x610000 $sel 0x620000 $image }
        'Flow'    { & $tool @opts write-flash 0x610000 $sel }
        'YOLO'    { & $tool @opts erase-region 0x610000 0x2000 }
    }
    if ($LASTEXITCODE) { throw 'USB write failed' }
} finally { Pop-Location }
