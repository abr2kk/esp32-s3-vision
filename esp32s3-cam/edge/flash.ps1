param([string]$Port = 'COM10', [switch]$CheckOnly)
throw 'Historical partition layout only. Disabled to protect S3 Vision P6 and its filesystem.'
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$python = Join-Path $root 'private\builder\Scripts\python.exe'
$tool = "$env:LOCALAPPDATA\Arduino15\packages\esp32\tools\esptool_py\5.3.1\esptool.exe"
if (!(Test-Path -LiteralPath $tool)) {throw "Missing esptool: $tool"}
$board = & $python -c "from serial.tools.list_ports import comports;print(next((p.device for p in comports() if p.serial_number=='CONFIGURE_BOARD_SERIAL' and p.vid==0x303a and p.pid==0x1001),''))"
if ($LASTEXITCODE -or !$board -or $board -ne $Port) {throw "Expected the configured ESP32-S3 on $Port, found '$board'."}
Push-Location -LiteralPath (Join-Path $root 'private\b')
try {
    foreach ($part in 'bootloader\bootloader.bin','partition_table\partition-table.bin','s3yolo.bin') {
        if (!(Test-Path -LiteralPath $part -PathType Leaf)) {throw "Missing $part. Run edge\build.ps1 first."}
    }
    $bytes = (Get-Item -LiteralPath 's3yolo.bin').Length
    if ($bytes -lt 3000000 -or $bytes -gt 0x600000) {throw "Unexpected YOLO image size $bytes."}
    Write-Host "ESP32-S3 $Port, s3yolo.bin $bytes bytes"
    if (!$CheckOnly) {
        & $tool --chip esp32s3 --port $Port --baud 460800 --after watchdog-reset write-flash --flash-mode dio --flash-freq 80m --flash-size 16MB 0 bootloader/bootloader.bin 0x8000 partition_table/partition-table.bin 0x10000 s3yolo.bin
        if ($LASTEXITCODE) {throw 'Flash failed'}
    }
} finally {
    Pop-Location
}
